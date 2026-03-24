from langsmith.run_helpers import get_current_run_tree, traceable


@traceable(name="demo.trace")
def f():
    rt = get_current_run_tree()
    print("inside type=", type(rt))
    print("inside attrs=", {k: getattr(rt, k, None) for k in ["id", "run_id", "trace_id", "name"]})
    return "ok"


if __name__ == "__main__":
    print("call result:", f())
    rt_out = get_current_run_tree()
    print("outside=", rt_out)
