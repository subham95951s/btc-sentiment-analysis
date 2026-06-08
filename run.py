import argparse
import yaml
import json
import logging
import time
import sys
import pandas as pd
import numpy as np

def setup_logging(log_file):
    logger = logging.getLogger('mlops_job')
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler(log_file, mode='w')
    fh.setLevel(logging.INFO)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    # Also log to stdout for docker
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    return logger

def write_metrics(output_file, data):
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)
    # Print to stdout as required by docker
    print(json.dumps(data, indent=2))

def main():
    start_time = time.time()
    
    parser = argparse.ArgumentParser(description='MLOps Batch Job')
    parser.add_argument('--input', required=True, help='Input CSV file')
    parser.add_argument('--config', required=True, help='Config YAML file')
    parser.add_argument('--output', required=True, help='Output metrics JSON file')
    parser.add_argument('--log-file', required=True, help='Log file path')
    args = parser.parse_args()

    # Initial logger setup, if it fails, we will just use print or a basic logger
    logger = setup_logging(args.log_file)
    logger.info("Job started")

    version = "unknown"
    
    try:
        # 1) Load + validate config
        try:
            with open(args.config, 'r') as f:
                config = yaml.safe_load(f)
        except Exception as e:
            raise ValueError(f"Failed to load config: {e}")

        if not isinstance(config, dict):
            raise ValueError("Invalid config structure: must be a dictionary")

        required_keys = ['seed', 'window', 'version']
        for k in required_keys:
            if k not in config:
                raise ValueError(f"Missing required config key: {k}")

        seed = config['seed']
        window = config['window']
        version = config['version']

        if not isinstance(window, int) or window <= 0:
            raise ValueError("Window must be a positive integer")

        logger.info(f"Config loaded + validated. seed={seed}, window={window}, version={version}")
        
        # Set seed
        np.random.seed(seed)

        # 2) Load + validate dataset
        try:
            df = pd.read_csv(args.input)
            
            # Fallback for poorly formatted CSVs where the entire row is wrapped in quotes
            if len(df.columns) == 1 and ',' in df.columns[0]:
                import io
                with open(args.input, 'r') as f:
                    lines = [line.strip().strip('"') for line in f.readlines()]
                df = pd.read_csv(io.StringIO('\n'.join(lines)))
                
        except FileNotFoundError:
            raise ValueError(f"Missing input file: {args.input}")
        except pd.errors.EmptyDataError:
            raise ValueError("Empty input file")
        except Exception as e:
            raise ValueError(f"Invalid CSV format: {e}")

        if df.empty:
            raise ValueError("Input file is empty")

        if 'close' not in df.columns:
            raise ValueError("Missing required column: 'close'")

        rows_processed = len(df)
        logger.info(f"Loaded {rows_processed} rows from {args.input}")

        # 3) Rolling mean
        logger.info("Computing rolling mean")
        df['rolling_mean'] = df['close'].rolling(window=window).mean()

        # 4) Signal
        logger.info("Generating signals")
        # For the first window-1 rows, rolling_mean is NaN. close > NaN is False, so signal is 0. This is consistent.
        df['signal'] = (df['close'] > df['rolling_mean']).astype(int)

        # 5) Metrics + timing
        signal_rate = float(df['signal'].mean())
        latency_ms = int((time.time() - start_time) * 1000)

        metrics = {
            "version": version,
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": round(signal_rate, 4),
            "latency_ms": latency_ms,
            "seed": seed,
            "status": "success"
        }

        logger.info(f"Metrics summary: rows={rows_processed}, signal_rate={signal_rate:.4f}, latency_ms={latency_ms}")
        logger.info("Job ended with status: success")
        write_metrics(args.output, metrics)

    except Exception as e:
        logger.error(f"Job failed with exception: {str(e)}")
        metrics = {
            "version": version,
            "status": "error",
            "error_message": str(e)
        }
        write_metrics(args.output, metrics)
        logger.info("Job ended with status: error")
        sys.exit(1)

if __name__ == "__main__":
    main()
