from collections import UserDict
from datetime import datetime, timedelta
from functools import wraps
import pickle

class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)
    
class Name(Field):
    def __init__(self, value):
        if not value:
            raise ValueError("Name cannot be empty")   
        super().__init__(value)

class Phone(Field):
    def __init__(self, value):
        if not value.isdigit() or len(value) != 10:
            raise ValueError("Phone must be 10 digits")
        super().__init__(value)

class Birthday(Field):
    def __init__(self, value):
        try:
            date = datetime.strptime(value, "%d.%m.%Y")
            super().__init__(date)
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")

class Record:
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone):
        self.phones.append(Phone(phone))

    def remove_phone(self, phone):
        self.phones = [p for p in self.phones if p.value != phone]
    
    def edit_phone(self, current_phone, new_phone):
        for p in self.phones:
            if p.value == current_phone:
                self.remove_phone(current_phone)
                self.add_phone(new_phone)
                return
        raise ValueError("Current phone not found")

    def find_phone(self, phone):
        for p in self.phones:
            if p.value == phone:
                return p
        return None
    
    def add_birthday(self, birthday):
        self.birthday = Birthday(birthday)

    def __str__(self):
        birthday_str = self.birthday.value.strftime('%d.%m.%Y') if self.birthday else 'Not set'
        return f"Contact name: {self.name.value}, phones: {'; '.join(p.value for p in self.phones)}, birthday: {birthday_str}"
    
class AddressBook(UserDict):
    def add_record(self, record: Record):
        if not isinstance(record, Record):
            raise TypeError(
                f"Expected Record instance, got {type(record).__name__}. "
                f"Use Record('name') to create a contact."
            )
        
        self.data[record.name.value] = record

    def find(self, name):
        return self.data.get(name)
    
    def delete(self, name):
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self):
        upcoming_week_birthdays = []
        current_date = datetime.today().date()

        for record in self.data.values():
            if record.birthday is None:
                continue

            user_birthday = record.birthday.value.date()
            birthday_this_year = user_birthday.replace(year=current_date.year)

            if birthday_this_year < current_date:
                birthday_this_year = user_birthday.replace(year=current_date.year + 1)

            days_until_birthday = (birthday_this_year - current_date).days

            if 0 <= days_until_birthday <= 7:
                congratulation_date = birthday_this_year

                if birthday_this_year.weekday() >= 5:
                    days_to_add = 7 - birthday_this_year.weekday()
                    congratulation_date = birthday_this_year + timedelta(days=days_to_add)

                upcoming_week_birthdays.append({
                    "name": record.name.value,
                    "congratulation_date": congratulation_date.strftime("%d.%m.%Y")
                })

        return upcoming_week_birthdays
    
    def save_data(self, filename="addressbook.pkl"):
        with open(filename, "wb") as f:
            pickle.dump(self, f)

def parse_input(user_input):
    if not user_input.strip():
        return "", []
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, *args

def input_error(func):
    @wraps(func)
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return str(e) if str(e) else "Give me name and phone please."
        except KeyError:
            return "Contact not found."
        except IndexError:
            return "Give me name and phone please."
    return inner

@input_error
def add_contact(args, book: AddressBook):
    if len(args) < 2:
        return "Give me name and phone please."
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message

@input_error
def change_contact(args, book: AddressBook):
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    if not record:
        raise KeyError
    record.edit_phone(old_phone, new_phone)
    return "Contact updated."


@input_error
def get_phone(args, book):
    name = args[0] 
    record = book.find(name)
    if not record:
        raise KeyError
    return f"{name}'s phone number: {record.phones[0].value if record.phones else 'No phone number set'}"

@input_error
def list_contacts(book):
    if not book.data:
        return "No contacts found."
    return "\n".join(str(record) for record in book.data.values())

@input_error
def add_birthday(args, book):
    name, birthday, *_ = args
    record = book.find(name)
    if not record:
        raise KeyError
    record.add_birthday(birthday)
    return "Birthday added."

@input_error
def show_birthday(args, book):
    name = args[0]
    record = book.find(name)
    if not record:
        raise KeyError
    if not record.birthday:
        return f"{name} has no birthday set."
    return f"{name}'s birthday: {record.birthday.value.strftime('%d.%m.%Y')}"

@input_error
def birthdays(args, book):
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays."
    return "\n".join(
        f"{item['name']}: {item['congratulation_date']}" 
        for item in upcoming
    )

def load_data(filename="addressbook.pkl"):
    try:
        with open(filename, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        return AddressBook()

def main():
    filename = "addressbook.pkl"
    book = load_data(filename)
    print("Welcome to the assistant bot!")

    try:
        while True:
            user_input = input("Enter a command: ")
            command, *args = parse_input(user_input)

            if not command:
                continue

            if command in ["close", "exit"]:
                book.save_data(filename)
                print("Good bye!")
                break

            elif command == "hello":
                print("How can I help you?")

            elif command == "add":
                print(add_contact(args, book))

            elif command == "change":
                print(change_contact(args, book))

            elif command == "phone":
                print(get_phone(args, book))

            elif command == "all":
                print(list_contacts(book))

            elif command == "add-birthday":
                print(add_birthday(args, book))

            elif command == "show-birthday":
                print(show_birthday(args, book))

            elif command == "birthdays":
                print(birthdays(args, book))

            else:
                print("Invalid command.")

    except KeyboardInterrupt:
        book.save_data(filename)
        print("Good bye!")

if __name__ == "__main__":
    main()
