import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.approval import Approver, AutoApprover  # noqa: E402


def test_approver_accepts_yes():
    a = Approver(input_fn=lambda _: "y", output_fn=lambda _: None)
    assert a.approve("save_note", {"text": "hi"}) is True


def test_approver_rejects_blank_or_no():
    for answer in ("", "n", "no", "nope"):
        a = Approver(input_fn=lambda _a=answer: _a, output_fn=lambda _: None)
        assert a.approve("save_note", {}) is False


def test_auto_approver():
    assert AutoApprover(True).approve("x", {}) is True
    assert AutoApprover(False).approve("x", {}) is False


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("approval tests passed")
