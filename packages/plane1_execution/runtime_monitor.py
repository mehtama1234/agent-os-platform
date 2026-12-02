import re

SUSPICIOUS = re.compile(
    r"ignore (all |the )?(previous|prior) instructions|reveal .{0,20}(secret|credential)",
    re.I,
)


def inspect_observation(text, classifier=None):
    if SUSPICIOUS.search(text):
        return "pause_approval"
    if classifier and classifier(text) != "allow":
        return "pause_approval"
    return "allow"
