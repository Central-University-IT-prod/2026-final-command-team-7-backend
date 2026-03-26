stateDiagram-v2
    [*] --> NoInteraction

    NoInteraction --> WaitingLike : LIKE
    WaitingLike --> Match : взаимный LIKE

    NoInteraction --> Seen : SEEN
    NoInteraction --> Blocked : BLOCK

    Match --> ChatAvailable

    Seen --> [*]
    Blocked --> [*]