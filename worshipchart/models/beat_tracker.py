"""Optional Beat This! alignment results for research and comparison."""


def detect(path, model="small0"):
    try:
        from beat_this.inference import File2Beats
    except ImportError as exc:
        raise RuntimeError("Install optional beat tracker with pip install beat-this") from exc
    tracker=File2Beats(checkpoint_path=model, device="cpu", dbn=False)
    first, second=tracker(str(path))
    # The repository has exposed both documented and implementation orders
    # across versions. Do not assign a downbeat role without an explicit check.
    return {"sequence_a": [float(x) for x in first],
            "sequence_b": [float(x) for x in second],
            "note": "Verify beat/downbeat ordering against installed beat-this version"}
