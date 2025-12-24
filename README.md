# wf_control_lab

## Execute Workflow
```bash
gcloud workflows execute control-workflow-lab \
  --location asia-east1 \
  --data '{
    "promql": "dummy",
    "api_url": "https://quota-checker-1075612823060.asia-east1.run.app"
  }'
```
