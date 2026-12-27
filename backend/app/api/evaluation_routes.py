"""Local saved-evaluation report routes."""

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException


REPORT_PATH = Path(__file__).resolve().parents[3] / "evaluation" / "evaluation_report.json"
EXTENDED_REPORT_PATH = Path(__file__).resolve().parents[3] / "evaluation" / "evaluation_extended_report.json"


def create_evaluation_router(report_path: str | Path = REPORT_PATH) -> APIRouter:
    router = APIRouter()
    path = Path(report_path)

    def report():
        if not path.exists():
            raise HTTPException(status_code=404, detail="No evaluation report has been generated.")
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise HTTPException(status_code=500, detail=f"Evaluation report could not be read: {exc}") from exc

    @router.get("/evaluation")
    def evaluation():
        return report()

    @router.get("/evaluation/details")
    def evaluation_details():
        current = report()
        return {
            "dataset_size": current.get("dataset_size"),
            "evaluation_timestamp": current.get("evaluation_timestamp"),
            "aggregate_metrics": current.get("aggregate_metrics"),
            "documents": current.get("documents", []),
            "preprocessing_benchmark": current.get("preprocessing_benchmark", []),
            "limitations": current.get("limitations", []),
        }

    @router.get("/evaluation/extended")
    def extended_evaluation():
        if not EXTENDED_REPORT_PATH.exists():
            raise HTTPException(status_code=404, detail="No extended evaluation report has been generated.")
        try:
            return json.loads(EXTENDED_REPORT_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise HTTPException(status_code=500, detail=f"Extended report could not be read: {exc}") from exc

    return router
