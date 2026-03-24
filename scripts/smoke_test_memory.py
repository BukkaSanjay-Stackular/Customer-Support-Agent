from app.services.chat_service import ChatService
from app.models.chat import ChatRequest


def main() -> None:
    service = ChatService.get_instance()
    conversation_id = "demo-convo-orderid-memory"

    r1 = service.chat(
        ChatRequest(message="I have an issue with my order. ORD-10001", conversation_id=conversation_id)
    )
    print("TURN1", r1.model_dump())
    print("---")

    r2 = service.chat(
        ChatRequest(message="actually i want to cancel this order", conversation_id=conversation_id)
    )
    print("TURN2", r2.model_dump())


if __name__ == "__main__":
    main()
