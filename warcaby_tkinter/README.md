# Warcaby 8×8 w Tkinter

Gra na planszy 8×8 z **latającą damką w stylu polskich warcabów**, bez bibliotek zewnętrznych.

## Uruchomienie

Wymagany jest Python 3.10+ z Tkinterem. W katalogu projektu uruchom:

```bash
python3 main.py
```

## Zasady

- pionki chodzą i biją po skosie do przodu;
- bicie jest obowiązkowe, a pełna sekwencja wielokrotnego bicia wykonywana jest jednym kliknięciem pola docelowego;
- pionek na ostatnim rzędzie zostaje damką; zgodnie z tym wariantem promocja kończy ruch;
- damki poruszają się po całej wolnej przekątnej, biją z odległości i mogą
  lądować na dowolnym pustym polu za zbitą figurą;
- przegrywa strona bez legalnego ruchu.

## AI

Silnik używa minimax z odcięciami alpha-beta, sortowaniem ruchów i iterative deepening. Gdy AI przegrywa, głębokość rośnie o 1–2. Pozycje z wymuszonym biciem oraz ruchy bicia/promocji dostają ograniczone rozszerzenia taktyczne. Panel pokazuje wynik każdej ukończonej iteracji.

Głębokość 4–6 jest wygodna do gry. Wyższe wartości mogą liczyć długo, zależnie od komputera i pozycji.
