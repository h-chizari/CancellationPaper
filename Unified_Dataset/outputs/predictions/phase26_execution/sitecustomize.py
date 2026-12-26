"""Read-only timing and feature instrumentation for the Phase 26.4 CLI commands."""
import atexit
import cProfile
import importlib
import json
import os
from pathlib import Path
import sys
from time import perf_counter
import warnings

try:
    sys.path.insert(0, str((Path.cwd() / "Unified_Dataset/scripts").resolve()))
    system = importlib.import_module("26_validate_prediction_robustness_system")
    R = system.R
    mode = os.environ["PHASE26_DIAGNOSTICS_MODE"]
    log = Path(os.environ["PHASE26_DIAGNOSTICS_PATH"])

    def event(stage, **fields):
        with log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(dict(stage=stage, **fields), allow_nan=False) + "\n")

    def observe(stage, original, labels):
        def instrument(*args, **kwargs):
            detail = labels(*args, **kwargs)
            event(stage, status="started", **detail)
            start = perf_counter()
            try:
                result = original(*args, **kwargs)
            except BaseException:
                event(stage, status="failed", seconds=perf_counter()-start, **detail)
                raise
            event(stage, status="complete", seconds=perf_counter()-start, **detail)
            return result
        return instrument

    event("instrumentation_ready", mode=mode)
    atexit.register(lambda: event("peak_memory", **system.peak_memory()))
    if mode == "prediction":
        current_panel = None
        cohort = {31985: "complete_case", 40114: "duration_720"}
        contexts = {}
        R.P0.fit = observe("p0_table", R.P0.fit, lambda train: dict(train_cases=len(train)))
        R.P0.predict = observe("p0_prediction", R.P0.predict,
                               lambda cases, table, global_q, m: dict(cases=len(cases), p0_threshold=m))
        original_fit_models = R.P1.fit_models
        original_predict = R.P1.predict
        R.P1.lgb.LGBMRegressor.fit = observe(
            "lightgbm_fit", R.P1.lgb.LGBMRegressor.fit,
            lambda self, x, y, *a, **kw: dict(panel=current_panel, alpha=self.alpha,
                                             train_cases=x.shape[0], encoded_features=x.shape[1]))

        def fit_models(train, features, jobs):
            global current_panel
            R.require(len(train) in cohort and features == [R.PROC] and jobs == 4,
                      "Only frozen formal subset LightGBM fits are allowed")
            current_panel = cohort[len(train)]
            R.require(R.P1.PARAMS == R.PARAMS and R.P1.lgb.__version__ == R.LGB_VERSION, "Model lock mismatch")
            result = original_fit_models(train, features, jobs)
            contexts[id(result)] = (current_panel, train)
            return result

        def predict(models, cases, features):
            panel, train = contexts[id(models)]
            R.require_split(cases, "validation")
            start = perf_counter()
            with warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter("always")
                result = original_predict(models, cases, features)
            event("lightgbm_prediction", panel=panel, cases=len(cases), seconds=perf_counter()-start)
            for warning in captured:
                text = str(warning.message)
                R.require(text == "X does not have valid feature names, but LGBMRegressor was fitted with feature names",
                          "Unexpected prediction warning")
                event("lightgbm_warning", panel=panel, category=warning.category.__name__, message=text)
                warnings.showwarning(warning.message, warning.category, warning.filename, warning.lineno)
            start = perf_counter()
            for q, pipeline in models.items():
                original = result["P50" if q == .5 else "P90_RAW"].to_numpy()
                event("encoding_check", panel=panel, **system.encode_check(pipeline, train, cases, q, original))
            import numpy as np
            R.require(np.array_equal(result.P90, np.maximum(result.P50, result.P90_RAW))
                      and np.array_equal(result.CROSSING, result.P90_RAW.lt(result.P50)),
                      "Original and repaired quantiles disagree")
            event("encoding_audit", panel=panel, seconds=perf_counter()-start)
            return result

        R.P1.fit_models = fit_models
        R.P1.predict = predict
        archive_type = R.VerifiedArchive
        original_archive_subset = archive_type.for_panel
        archive_type.for_panel = observe("archived_p1_prediction", original_archive_subset,
                                         lambda self, cases: dict(cases=len(cases)))
    elif mode == "statistics":
        profiler = cProfile.Profile()
        profiler.enable()

        def statistics_timings():
            profiler.disable()
            for entry in profiler.getstats():
                code = entry.code
                if (hasattr(code, "co_name") and Path(code.co_filename).name == "26_evaluate_prediction_robustness.py"
                        and code.co_name in {"load_input", "calculate", "sample_population", "write_output"}):
                    event("statistics_" + code.co_name, seconds=entry.totaltime, calls=entry.callcount)

        atexit.register(statistics_timings)
    else:
        raise RuntimeError("Unknown instrumentation mode")
except BaseException:
    # Python otherwise treats sitecustomize import failure as nonfatal.
    sys.stderr.write("Phase 26.4 instrumentation initialization failed.\n")
    os._exit(29)

