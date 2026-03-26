stateDiagram-v2
    [*] --> Matched : взаимный LIKE

    Matched --> ChatCreated : создан чат
    ChatCreated --> Messaging : обмен сообщениями (HTTP / WS)

    Messaging --> Messaging : отправка / получение сообщений