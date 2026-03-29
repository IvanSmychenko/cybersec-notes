# Reverse engineering `pswhashwith`

В этой директории показан пример восстановления алгоритма обфусцированного Android-метода через анализ APK в JADX. JADX позволяет декомпилировать DEX/APK в Java-подобный код и пройти по цепочке вызовов до нужной логики.

## Что разбиралось

В `Secondctivity` значение `pswhashwith` сохраняется так:

```java
.putString("pswhashwith", Secondctivity.s(this.password + this.f1771d))
```

То есть нужно было восстановить:
- метод `s(...)`;
- значение `f1771d`.

Что делает: 
- `s(...)`
- `Secondctivity.s(...)` считает SHA-1 от UTF-8 строки и кодирует результат через android.util.Base64.encodeToString(..., 0).
- Флаг 0 — это Base64.DEFAULT, поэтому в выходной строке есть перевод строки `\n`, который в XML отображается как `&#10;`.

### Как находится `f1771d`
Цепочка вызовов:
- `Secondctivity` → `new y0.a(username, password).c.f2346a`;
- `y0.a` подготавливает аргументы;
- `d.r` формирует итоговую строку.

## Итог:
```java
f1771d = Base64_DEFAULT([ first_byte(password), (byte)(first_byte(username) >> 1) ]) + username.toUpperCase()
```

### Восстановленный алгоритм
```java
username_upper = username.toUpperCase()
first_password_byte = password.getBytes()
shifted_username_byte = username.getBytes() >> 1

extra = Base64_DEFAULT([first_password_byte, (byte) shifted_username_byte]) + username_upper
pswhashwith = Base64_DEFAULT(SHA1(UTF8(password + extra)))
```

## Результат
При одинаковых входных данных скрипт из репозитория формирует те же `pswhashed` и `pswhashwith`, что и приложение.
