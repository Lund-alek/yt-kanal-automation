import json

from . import config


def load_used_topics():
    if not config.TOPICS_USED_FILE.exists():
        return []
    return json.loads(config.TOPICS_USED_FILE.read_text())


def mark_topic_used(topic):
    used = load_used_topics()
    used.append(topic)
    config.TOPICS_USED_FILE.write_text(json.dumps(used, indent=2))


def load_current_script(path=None):
    path = path or config.CURRENT_SCRIPT_FILE
    return json.loads(path.read_text())
