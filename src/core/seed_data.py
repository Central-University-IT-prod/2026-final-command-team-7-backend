from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.models.models import UserModel


async def create_seed_data(db: AsyncSession):
    exists = await db.scalar(select(UserModel.t_id).where(UserModel.t_id == "1"))
    if exists:
        return

    user1 = UserModel(
        t_id="1",
        name="Александр",
        role="ADMIN",
        about="Люблю технологии, длинные прогулки по городу и разговоры о стартапах. Часто работаю допоздна, но всегда нахожу время на хороший кофе.",
        age=35,
        city="Москва",
        gender="male",
        mcc=[5814, 5732, 5942],
    )

    user2 = UserModel(
        t_id="2",
        name="Мария",
        role="USER",
        about="Графический дизайнер. Обожаю выставки, уютные кофейни и атмосферные книги. Люблю людей с чувством юмора.",
        age=27,
        city="Санкт-Петербург",
        gender="female",
        mcc=[5814, 5947, 5992],
    )

    user3 = UserModel(
        t_id="3",
        name="Иван",
        role="USER",
        about="Backend-разработчик, который по выходным выбирается в горы или просто гуляет без маршрута. Нравятся спокойные и умные люди.",
        age=29,
        city="Казань",
        gender="male",
        mcc=[5732, 5816, 5941],
    )

    user4 = UserModel(
        t_id="4",
        name="Екатерина",
        role="USER",
        about="Работаю в маркетинге, люблю красивые места, вкусную еду и вечерние разговоры обо всём на свете. Часто путешествую по России.",
        age=31,
        city="Екатеринбург",
        gender="female",
        mcc=[5812, 4722, 5651],
    )

    user5 = UserModel(
        t_id="5",
        name="Дмитрий",
        role="USER",
        about="Увлекаюсь аналитикой, нейросетями и настольными играми. Ищу интересные знакомства и людей, с которыми легко общаться.",
        age=33,
        city="Новосибирск",
        gender="male",
        mcc=[5734, 5815, 5945],
    )

    user6 = UserModel(
        t_id="6",
        name="Анна",
        role="USER",
        about="Очень люблю музыку, йогу и теплые летние вечера. Мне нравятся искренние люди, которые умеют слушать и чувствовать.",
        age=26,
        city="Краснодар",
        gender="female",
        mcc=[5942, 7997, 5814],
    )

    user7 = UserModel(
        t_id="7",
        name="Сергей",
        role="USER",
        about="Предприниматель, постоянно в движении. Люблю хорошие рестораны, спорт и людей, которые знают, чего хотят от жизни.",
        age=37,
        city="Москва",
        gender="male",
        mcc=[5812, 7991, 5541],
    )

    user8 = UserModel(
        t_id="8",
        name="Ольга",
        role="USER",
        about="Фотограф и немного мечтательница. Люблю море, винтажные вещи и красивые истории. Верю, что харизма важнее идеальности.",
        age=30,
        city="Сочи",
        gender="female",
        mcc=[5946, 5691, 7011],
    )

    user9 = UserModel(
        t_id="9",
        name="Максим",
        role="USER",
        about="Работаю в IT, но вне работы стараюсь жить активно: бег, поездки, новые заведения. Нравится лёгкость в общении.",
        age=28,
        city="Нижний Новгород",
        gender="male",
        mcc=[5732, 7997, 5814],
    )

    user10 = UserModel(
        t_id="10",
        name="Дарья",
        role="USER",
        about="Учусь, много читаю и люблю людей, с которыми можно и посмеяться, и поговорить глубоко. Ценю внимание, ум и искренность.",
        age=22,
        city="Воронеж",
        gender="female",
        mcc=[5942, 5814, 7832],
    )

    db.add(user1)
    db.add(user2)
    db.add(user3)
    db.add(user4)
    db.add(user5)
    db.add(user6)
    db.add(user7)
    db.add(user8)
    db.add(user9)
    db.add(user10)

    await db.commit()