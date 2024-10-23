from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import calendar
import datetime

def get_month(month: int, lang:str ='ru'):
    ''' Returns string month name from its number in calendar '''
    if lang=='ru':
        months = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
                  "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь","Декабрь"]
    elif lang=='en':
        months = ["January", "February", "March", "April", "May", "June",
                  "July", "August", "September", "October", "November", "December"]
    else:
        return None

    return months[month-1]


def generate_calendar(year, month, lang = 'ru'):
    markup = InlineKeyboardMarkup(row_width=7) # There are 7 days in the week, that's why width is 7

    # Creating the top of the calendar
    markup.insert(InlineKeyboardButton(text=f"{get_month(month)} {year}",
                                       callback_data=f"dummy")).row()

    # Creating row with weekdays
    weekdays = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'] if lang=='ru' else \
        ['Mn', 'Tu', 'Wd', 'Th', 'Fr', 'St', 'Sn']
    for weekday in weekdays:
        markup.insert(InlineKeyboardButton(text=weekday, callback_data="dummy"))

    num_days = calendar.monthrange(year, month)[1] # Length of the month
    first_weekday = calendar.monthrange(year, month)[0] # First weekday of the month
    last_weekday = calendar.weekday(year, month, num_days) # Last weekday of the month

    for day in range(1, num_days + 1):
        if day == 1:
            # Before putting the first day in keyboard, we put 'placeholders' on weekdays before first day
            [markup.insert(InlineKeyboardButton(text=" ", callback_data="dummy")) for _ in range(first_weekday)]

        markup.insert(InlineKeyboardButton(text=str(day), callback_data=f"day_{day}_{month}_{year}"))

    # Putting placeholders to the end of the month
    [markup.insert(InlineKeyboardButton(text=" ", callback_data="dummy")) for _ in range(6-last_weekday)]

    # Month switcher
    previous_month = datetime.datetime(year, month, 1) - datetime.timedelta(days=1)
    next_month = datetime.datetime(year, month, num_days) + datetime.timedelta(days=1)
    markup.row()
    markup.insert(InlineKeyboardButton(text="<<", callback_data=f"prev_{previous_month.month}_{previous_month.year}"))
    markup.insert(InlineKeyboardButton(text=">>", callback_data=f"next_{next_month.month}_{next_month.year}"))

    return markup