import asyncio

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from .config import BOT_TOKEN
from .handlers import start, expiring, stock_out, barcode


async def main():
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    dp.include_router(start.router)
    dp.include_router(expiring.router)
    dp.include_router(stock_out.router)
    dp.include_router(barcode.router)

    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
