# User State Diagram

```mermaid
stateDiagram-v2
    [*] --> Active : пользователь создан

    Active --> Blocked : is_active = false
    Blocked --> Active : is_active = true