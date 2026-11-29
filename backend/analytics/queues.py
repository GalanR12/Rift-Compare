QUEUE_NAMES = {
    420: "Ranked Solo/Duo",
    440: "Ranked Flex",
}

SUPPORTED_QUEUES = frozenset(QUEUE_NAMES)


def queue_name(queue_id: int) -> str:
    return QUEUE_NAMES[queue_id]
