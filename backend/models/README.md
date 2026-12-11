# Model files

| File | Committed | What it is |
|---|---|---|
| `cls_model.joblib` | yes | The served LightGBM classifier (54 features, 1.4 MB). The API and the Docker image load it |
| `cls_schema.json` | yes | Feature names, classes, typical values and ranges |
| `model_bundle.joblib` | no | Same model in the lab-manual layout (`pipeline`, `features`, `task`, `model_version`); create it with `python -m backend.scripts.export_bundle` |
| `feature_schema.json` | yes | Left over from the earlier 300-feature demo; the current API does not use it |

To retrain: `python -m backend.scripts.run_cls_reproduction --rebuild`, then `python -m backend.scripts.export_bundle`
(the second command adds the typical values that the feature form and the explanations use). Without `cls_model.joblib`, `/predict` answers 503.
