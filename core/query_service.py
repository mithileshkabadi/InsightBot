from core.chat_router import route_message


def answer_question(message, settings=None):
    return route_message(message, settings)
