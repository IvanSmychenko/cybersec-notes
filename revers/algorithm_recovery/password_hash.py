#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import base64
import hashlib
from pathlib import Path
from xml.sax.saxutils import escape

# Имя файла такое куда будут сохранены креды
XML_FILE = Path("Secondctivity.xml")


def encode_like_android_base64(data: bytes) -> str:
    """
    Аналог android.util.Base64.encodeToString(..., Base64.DEFAULT).

    Выбран не base64.b64encode() так как:
    - В Android используется Base64.DEFAULT.
    - Такой режим не убирает символ перевода строки в конце.
    - В результате строка обычно заканчивается на '\n'.

    В Python поведение ближе всего повторяет base64.encodebytes(...),
    который тоже возвращает Base64-строку с переводом строки.
    """
    return base64.encodebytes(data).decode("ascii")


def sha1_to_android_base64(text: str) -> str:
    """
    Полный аналог метода Secondctivity.s(String str):

        Base64.encodeToString(
            MessageDigest.getInstance("SHA-1")
                .digest(str.getBytes(StandardCharsets.UTF_8)),
            0
        )

    Шаги:
    1. Взять входную строку.
    2. Закодировать её в UTF-8.
    3. Посчитать SHA-1.
    4. Закодировать результат в Android-style Base64.
    """
    sha1_digest = hashlib.sha1(text.encode("utf-8")).digest()
    return encode_like_android_base64(sha1_digest)


def get_first_java_byte(text: str) -> int:
    """
    Аналог Java-выражения text.getBytes()[0].

    В Java byte знаковый: диапазон от -128 до 127.
    В Python байты беззнаковые: диапазон от 0 до 255.
    Поэтому здесь вручную переводится первый байт в Java-представление.

    Пример:
    - Python byte 255 -> Java byte -1
    - Python byte 208 -> Java byte -48
    """
    raw_bytes = text.encode("utf-8")

    if not raw_bytes:
        raise ValueError("Строка пустая: нельзя взять getBytes()[0]")

    first_byte = raw_bytes[0]

    if first_byte > 127:
        return first_byte - 256

    return first_byte


def build_extra_string(username: str, password: str) -> str:
    """
    Полное восстановление значения f1771d.

    По коду:
        this.f3701a = str.toUpperCase();
        this.f3702b = str2.getBytes()[0];
        this.c = new r(this.f3701a, this.f3702b, str.getBytes()[0] >> 1);

    А в классе r:
        this.f2346a = Base64.encodeToString(new byte[]{b3, (byte) i2}, 0) + str;

    Итог такой:
    1. Взять username в верхнем регистре.
    2. Взять первый байт password.
    3. Взять первый байт username и сдвинуть вправо на 1 бит.
    4. Собрать массив из двух байтов.
    5. Закодировать его в Android Base64.
    6. Прописать username.upper().

    Важно:
    Base64 от двух байтов тоже заканчивается '\n', потому что используется
    Android Base64.DEFAULT. Этот перевод строки входит в итоговую строку.
    """
    username_upper = username.upper()

    first_password_byte = get_first_java_byte(password)
    shifted_username_byte = get_first_java_byte(username) >> 1

    two_bytes = bytes([
        first_password_byte & 0xFF,
        shifted_username_byte & 0xFF,
    ])

    return encode_like_android_base64(two_bytes) + username_upper


def escape_text_for_android_xml(text: str) -> str:
    """
    Подготавливает текст для записи внутрь XML.

    escape(...) экранирует &, < и >.
    Но newline сам по себе в &#10; не превращает.
    Поэтому заменяем '\n' вручную, чтобы результат выглядел так же,
    как в XML на Android.
    """
    return escape(text).replace("\n", "&#10;")


def make_xml_string_tag(key: str, value: str) -> str:
    """
    Собирает одну строку вида:
        <string name="...">...</string>
    """
    safe_key = escape(key)
    safe_value = escape_text_for_android_xml(value)
    return f'    <string name="{safe_key}">{safe_value}</string>'


def build_secondctivity_xml(username: str, password: str) -> str:
    """
    Собирает весь XML-файл в нужном формате.

    Здесь считаются:
    - pswhashed   = s(password)
    - pswhashwith = s(password + f1771d)
    """
    password_hash = sha1_to_android_base64(password)
    extra_string = build_extra_string(username, password)
    password_hash_with_extra = sha1_to_android_base64(password + extra_string)

    return (
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n"
        "<map>\n"
        f"{make_xml_string_tag('pswhashed', password_hash)}\n"
        f"{make_xml_string_tag('psw', password)}\n"
        f"{make_xml_string_tag('name', username)}\n"
        f"{make_xml_string_tag('pswhashwith', password_hash_with_extra)}\n"
        "</map>\n"
    )


def main():
    # Получаем через input() из консоли.
    username = input("Введите name: ").strip()
    password = input("Введите password: ")

    if not username:
        raise ValueError("name не должен быть пустым")

    if not password:
        raise ValueError("password не должен быть пустым")

    # Считаем значения отдельно, чтобы оставить подробный вывод в лог.
    password_hash = sha1_to_android_base64(password)
    extra_string = build_extra_string(username, password)
    password_hash_with_extra = sha1_to_android_base64(password + extra_string)

    # Собираем XML и записываем файл в текущую директорию.
    xml_content = (
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n"
        "<map>\n"
        f"{make_xml_string_tag('pswhashed', password_hash)}\n"
        f"{make_xml_string_tag('psw', password)}\n"
        f"{make_xml_string_tag('name', username)}\n"
        f"{make_xml_string_tag('pswhashwith', password_hash_with_extra)}\n"
        "</map>\n"
    )

    XML_FILE.write_text(xml_content, encoding="utf-8", newline="\n")

    # Лог.
    print(f"Файл создан: {XML_FILE.resolve()}")
    print(f"name        = {username!r}")
    print(f"password    = {password!r}")
    print(f"pswhashed   = {password_hash!r}")
    print(f"pswhashwith = {password_hash_with_extra!r}")


if __name__ == "__main__":
    main()
