import random
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

API_TOKEN = "8668016358:AAFmOqsgH0bzpvrNGUacORynGbjpYH7Cch0"

bot = Bot(token=API_TOKEN)
dp = Dispatcher()
rooms = {}

class Game:
    def __init__(self):
        self.players = []
        self.names = {}
        self.hp = {}
        self.items = {}
        self.shells = []
        self.turn = 0
        self.started = False
        self.skip_turn = False
        self.double_damage = False

    def add_player(self, user):
        if user.id not in self.players:
            self.players.append(user.id)
            self.names[user.id] = user.first_name
            self.hp[user.id] = 4
            self.items[user.id] = random.sample([
                "🔪 Нож", "🍺 Пиво", "🚬 Сигареты", "👮 Наручники", "🔎 Лупа"
            ], 2)

    def start(self):
        self.started = True
        self.reload()

    def reload(self):
        self.shells = [1]*random.randint(1,3) + [0]*random.randint(2,4)
        random.shuffle(self.shells)

    def shell_view(self):
        live = self.shells.count(1)
        blank = self.shells.count(0)
        return "Патроны: " + "🟥"*live + "🟦"*blank

    def current(self):
        return self.players[self.turn]

    def next_turn(self):
        if self.skip_turn:
            self.skip_turn = False
        else:
            self.turn = (self.turn + 1) % len(self.players)

    def shoot(self, target):
        if not self.shells:
            self.reload()
        bullet = self.shells.pop(0)

        if bullet == 1:
            dmg = 2 if self.double_damage else 1
            self.hp[target] -= dmg
            self.double_damage = False

        return bullet

    def alive(self):
        return [p for p in self.players if self.hp[p] > 0]

    def status(self):
        return "\n".join([
            f"{self.names[p]}: {'❤️'*self.hp[p]}" for p in self.players if self.hp[p] > 0
        ])


def main_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔫 В себя", callback_data="self")],
        [InlineKeyboardButton(text="🎯 В противника", callback_data="choose_enemy")],
        [InlineKeyboardButton(text="🎒 Предметы", callback_data="items")]
    ])


def enemy_kb(game, current_user):
    buttons = []
    for p in game.alive():
        if p != current_user:
            name = game.names[p]
            hp = '❤️'*game.hp[p]
            buttons.append([InlineKeyboardButton(text=f"{name} {hp}", callback_data=f"shoot_{p}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def items_kb(items):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i, callback_data=f"use_{i}")] for i in items
    ])

@dp.message(Command("startgame"))
async def start(message: Message):
    rooms[message.chat.id] = Game()
    await message.answer("🎲 Игра создана! /join")

@dp.message(Command("join"))
async def join(message: Message):
    game = rooms.get(message.chat.id)
    if not game:
        return await message.answer("❌ Нет игры")
    game.add_player(message.from_user)
    await message.answer(f"✅ {message.from_user.first_name} присоединился")

@dp.message(Command("begin"))
async def begin(message: Message):
    game = rooms.get(message.chat.id)
    if not game or len(game.players) < 2:
        return await message.answer("❌ Нужно 2 игрока")
    game.start()
    await message.answer(
        "💀 Игра началась!\n" + game.shell_view() + "\n\n" + game.status(),
        reply_markup=main_kb()
    )

@dp.callback_query()
async def actions(call: CallbackQuery):
    game = rooms.get(call.message.chat.id)
    user = call.from_user.id

    if not game or user != game.current():
        return await call.answer("Не твой ход", show_alert=True)

    text = ""

    if call.data == "self":
        bullet = game.shoot(user)
        if bullet:
            text = "💥 Ты выстрелил в себя"
            game.next_turn()
        else:
            text = "😅 Пусто, ход остаётся"

    elif call.data == "choose_enemy":
        return await call.message.answer("Выбери цель:", reply_markup=enemy_kb(game, user))

    elif call.data.startswith("shoot_"):
        target = int(call.data.split("_")[1])
        bullet = game.shoot(target)
        if bullet:
            text = f"💥 Попадание в {game.names[target]}"
        else:
            text = "😅 Пусто"
        game.next_turn()

    elif call.data == "items":
        return await call.message.answer("Выбери предмет", reply_markup=items_kb(game.items[user]))

    elif call.data.startswith("use_"):
        item = call.data.split("_")[1]

        if item == "🔪 Нож":
            game.double_damage = True
            text = "🔪 Следующий выстрел x2"

        elif item == "🍺 Пиво":
            if game.shells:
                game.shells.pop(0)
            text = "🍺 Ты выбросил патрон"

        elif item == "🚬 Сигареты":
            game.hp[user] += 1
            text = "🚬 +1 HP"

        elif item == "👮 Наручники":
            game.skip_turn = True
            text = "🔒 Противник пропустит ход"

        elif item == "🔎 Лупа":
            if game.shells:
                text = f"🔍 Следующий патрон: {'БОЕВОЙ' if game.shells[0] else 'ПУСТОЙ'}"
            else:
                text = "Пусто"

        game.items[user].remove(item)

    alive = game.alive()
    if len(alive) == 1:
        winner = game.names[alive[0]]
        return await call.message.answer(f"🏆 Победил {winner}!")

    await call.message.answer(
        text + "\n\n" + game.shell_view() + "\n" + game.status(),
        reply_markup=main_kb()
    )

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())