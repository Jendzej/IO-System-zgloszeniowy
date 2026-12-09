#!/usr/bin/env sh
# Wysyła wiadomość na helpdesk@firma.pl przez API Mailpit (symulacja klienta poczty).
#
# Użycie:
#   ./scripts/wyslij-do-helpdesku.sh <nadawca> "<temat>" "<treść>"
#
# Przykłady:
#   # nowe zgłoszenie
#   ./scripts/wyslij-do-helpdesku.sh jan.kowalski@firma.pl "Nie działa mysz" "Mysz bezprzewodowa nie reaguje."
#   # komentarz do istniejącego zgłoszenia (znacznik [ZG-<nr>] w temacie)
#   ./scripts/wyslij-do-helpdesku.sh anna.nowak@firma.pl "Re: [ZG-5] VPN" "Router: TP-Link Archer C6."
#
# Zmienna MAILPIT_URL pozwala wskazać inny adres (domyślnie http://localhost:8026).

set -eu
FROM="${1:?Podaj adres nadawcy}"
SUBJECT="${2:?Podaj temat}"
TEXT="${3:?Podaj treść}"
MAILPIT_URL="${MAILPIT_URL:-http://localhost:8026}"
HELPDESK="${HELPDESK_EMAIL:-helpdesk@firma.pl}"

json_escape() {
  printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' | awk '{printf "%s\\n", $0}' | sed 's/\\n$//'
}

PAYLOAD=$(printf '{"From":{"Email":"%s"},"To":[{"Email":"%s"}],"Subject":"%s","Text":"%s"}' \
  "$(json_escape "$FROM")" "$HELPDESK" "$(json_escape "$SUBJECT")" "$(json_escape "$TEXT")")

curl -sS -X POST "$MAILPIT_URL/api/v1/send" -H "Content-Type: application/json" -d "$PAYLOAD"
echo
echo "Wysłano. Backend odbiera pocztę helpdesku co kilkanaście sekund (INBOUND_POLL_SECONDS)."
