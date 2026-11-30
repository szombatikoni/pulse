#!/bin/sh
# A kitelepített változat (image-címke) nyilvántartása a demószerveren.
# A deploy-workflow az /opt/pulse mappába másolja, és SSH-n hívja; kézzel is
# használható (README, Telepítés / demókörnyezet).
#
#   sh valtozat.sh rogzit <SHA>   sikeres kitelepítés után: a SHA lesz a futó
#                                 változat, az eddigi az előző; a mostani
#                                 compose-fájl és Caddyfile a hozzá tartozó,
#                                 bevált példány lesz;
#   sh valtozat.sh visszaallit    sikertelen kitelepítés után: a legutóbb
#                                 rögzített változat újraindítása, a hozzá
#                                 tartozó bevált compose-fájllal és Caddyfile-lal;
#   sh valtozat.sh takarit        az alkalmazás image-ei közül csak a futó és az
#                                 előző változatéi maradnak meg.
#
# Fájlok az /opt/pulse mappában:
#   deployed-tag                  a futó változat teljes (40 karakteres) SHA-ja;
#   previous-tag                  az előtte futó változaté;
#   docker-compose.yml.bevalt,    a deployed-tag változatával sikeresen futott
#   Caddyfile.bevalt              compose-fájl és Caddyfile (a rogzit menti);
#   docker-compose.override.yml   a compose minden parancsnál automatikusan
#                                 beolvassa: az image-címke alapértéke a futó
#                                 változat, így egy kézi `docker compose up`
#                                 sem vált át a latest címkére. A PULSE_TAG
#                                 környezeti változó továbbra is felülírja.
# A titkokat tartalmazó .env fájlhoz a szkript nem nyúl.
set -eu

cd "$(dirname "$0")"

REGISTRY=ghcr.io/szombatikoni

ellenoriz_sha() {
	case "$1" in
		*[!0-9a-f]*) echo "Hibás címke: $1 (a teljes, 40 karakteres commit SHA kell)" >&2; exit 2 ;;
	esac
	if [ "${#1}" -ne 40 ]; then
		echo "Hibás címke: $1 (a teljes, 40 karakteres commit SHA kell)" >&2
		exit 2
	fi
}

rogzit() {
	uj="$1"
	ellenoriz_sha "$uj"
	regi=$(cat deployed-tag 2>/dev/null || true)
	if [ -n "$regi" ] && [ "$regi" != "$uj" ]; then
		printf '%s\n' "$regi" > previous-tag
	fi
	# Előbb ideiglenes fájlba, majd átnevezés: félbeszakadáskor sem marad
	# csonka fájl.
	printf '%s\n' "$uj" > deployed-tag.tmp
	mv deployed-tag.tmp deployed-tag
	cat > docker-compose.override.yml.tmp <<EOF
# Automatikusan írja a valtozat.sh (rogzit); kézzel ne szerkeszd.
# A futó változat: $uj
services:
  api:
    image: $REGISTRY/pulse-api:\${PULSE_TAG:-$uj}
  worker:
    image: $REGISTRY/pulse-api:\${PULSE_TAG:-$uj}
  cql:
    image: $REGISTRY/pulse-cql:\${PULSE_TAG:-$uj}
  frontend:
    image: $REGISTRY/pulse-frontend:\${PULSE_TAG:-$uj}
EOF
	mv docker-compose.override.yml.tmp docker-compose.override.yml
	# A most bevált fájlok mentése: a visszaállás ezekből indul.
	for f in docker-compose.yml Caddyfile; do
		if [ -f "$f" ]; then
			cp -p "$f" "$f.bevalt.tmp"
			mv "$f.bevalt.tmp" "$f.bevalt"
		fi
	done
	echo "Rögzítve: futó változat $uj, előző: $(cat previous-tag 2>/dev/null || echo nincs)"
}

visszaallit() {
	if [ ! -s deployed-tag ]; then
		echo "Nincs korábban rögzített változat (első kitelepítés), nincs mire visszaállni."
		return 0
	fi
	cimke=$(cat deployed-tag)
	ellenoriz_sha "$cimke"
	echo "VISSZAÁLLÁS a legutóbb sikeresen kitelepített változatra: $cimke"
	# A bevált példányok visszamásolása (cp: ugyanaz az inode marad, így a
	# Caddy konténerbe kötött Caddyfile-ja is a visszamásolt tartalmat látja).
	for f in docker-compose.yml Caddyfile; do
		if [ -f "$f.bevalt" ]; then
			cp "$f.bevalt" "$f"
		else
			echo "Nincs bevált $f, a jelenlegi marad."
		fi
	done
	PULSE_TAG="$cimke" docker compose up -d --wait --wait-timeout 300 --remove-orphans
	docker compose exec -T caddy caddy reload --config /etc/caddy/Caddyfile || true
	docker compose ps
	echo "VISSZAÁLLÁS KÉSZ: a $cimke változat fut."
}

takarit() {
	jelenlegi=$(cat deployed-tag 2>/dev/null || true)
	if [ -z "$jelenlegi" ]; then
		echo "Nincs rögzített futó változat (deployed-tag), a takarítás kimarad."
		return 0
	fi
	elozo=$(cat previous-tag 2>/dev/null || true)
	# A futó konténerek image-ét a Docker amúgy sem törli; a hiba itt nem
	# állíthatja meg a kitelepítést, ezért minden törlés „|| true".
	docker images --filter "reference=$REGISTRY/pulse-*" --format '{{.Repository}}:{{.Tag}}' |
		while read -r kep; do
			cimke=${kep##*:}
			if [ "$cimke" != "$jelenlegi" ] && [ "$cimke" != "$elozo" ] && [ "$cimke" != "<none>" ]; then
				docker image rm "$kep" > /dev/null 2>&1 && echo "törölve: $kep" || true
			fi
		done
	# A címke nélkül maradt rétegek.
	docker image prune -f > /dev/null || true
}

case "${1:-}" in
	rogzit) rogzit "${2:-}" ;;
	visszaallit) visszaallit ;;
	takarit) takarit ;;
	*) echo "Használat: sh valtozat.sh rogzit <SHA> | visszaallit | takarit" >&2; exit 2 ;;
esac
