# MLOps Batch Job

A minimal MLOps-style batch job that computes a rolling mean and generates a signal based on input data.

## Features
- **Reproducibility**: Deterministic runs via configuration and seed.
- **Observability**: Outputs JSON metrics and writes detailed logs.
- **Deployment**: Fully containerized with Docker for single-command execution.

## Files
- `run.py`: The main script to execute the batch job.
- `config.yaml`: Configuration parameters for the run.
- `data.csv`: Input dataset containing OHLCV records.
- `requirements.txt`: Python dependencies.
- `Dockerfile`: Defines the Docker image for the batch job.

## Local Execution

1. Create a virtual environment and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the script:
   ```bash
   python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
   ```

## Docker Execution

1. Build the Docker image:
   ```bash
   docker build -t mlops-task .
   ```
2. Run the container:
   ```bash
   docker run --rm mlops-task
   ```

## Example Outputs

### `metrics.json` (Success)
```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.5015,
  "latency_ms": 15,
  "seed": 42,
  "status": "success"
}
```

### `metrics.json` (Error)
```json
{
  "version": "v1",
  "status": "error",
  "error_message": "Missing required config key: window"
}
```
