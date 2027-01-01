#!/usr/bin/env bash
# Un turno del lector: mira el radar cada PASO segundos durante MIN minutos y publica cada barrido nuevo en la rama "datos"
# (vivo.json, y nubes.json con el movimiento de las tormentas). Cada cuatro vueltas busca además cifras oficiales nuevas del caudal del río (rio.json),
# y cada 10 minutos lanza el cálculo regional (region.yml), porque GitHub se salta muchas de sus ejecuciones programadas.
# Termina antes si llega FIN o si se desactiva el flujo vigia en GitHub. Lo llama .github/workflows/vigia.yml.
# Deja sigue=si en GITHUB_OUTPUT cuando corresponde lanzar otro turno.
set -u
AQUI=$(cd "$(dirname "$0")" && pwd)
PASO=${PASO:-60}  # mirar si hay un barrido nuevo pide un solo byte a la UDEP
ini=$(date +%s); fin=$(date -d "$FIN" +%s) || exit 1
tope=$((ini + MIN * 60)); sigue=si

mkdir -p sal && cd sal && git init -q -b datos
git config user.name vigia; git config user.email vigia@users.noreply.github.com
git remote add o "$REMOTO"
for i in 1 2 3; do timeout 60 git fetch -q --depth 1 o datos && break; sleep $((i * 3)); done
git show FETCH_HEAD:vivo.json > vivo.json || rm -f vivo.json
for a in rio nubes acum; do git show FETCH_HEAD:$a.json > $a.json 2> /dev/null || rm -f $a.json; done

# GitHub sirve cada dirección con una copia de hasta 5 minutos. Por eso cada archivo queda también en a0/ … a7/ (es el mismo contenido,
# no ocupa más) y la página pide una carpeta distinta cada minuto: cuando vuelve a la primera, esa copia ya venció.
# hora.json dice, en pocos bytes, de cuándo es cada archivo, para no descargar los grandes si no hay nada nuevo.
publica() {  # una sola confirmación, sin historial
  for a in vivo.json rio.json nubes.json acum.json; do [ ! -f $a ] || git add $a; done
  python3 -c '
import json
def l(f, g):
    try: return g(json.load(open(f, encoding="utf-8")))
    except Exception: return 0
print(json.dumps({"v": l("vivo.json", lambda o: o["radar"]["t"]), "n": l("nubes.json", lambda o: o["t"]), "r": l("rio.json", lambda o: o["rev"])}))' > hora.json && git add hora.json
  git ls-files -s | grep -v / | while read -r m s _ f; do for k in 0 1 2 3 4 5 6 7; do printf '%s %s 0\ta%s/%s\n' "$m" "$s" $k "$f"; done; done | git update-index --index-info
  timeout 60 git push -q -f o "$(git commit-tree "$(git write-tree)" -m datos)":refs/heads/datos
}

# GitHub apaga solo los flujos de un repositorio sin cambios en 60 días («disabled_inactivity»). Se vuelven a activar al empezar cada turno
# y en cuanto aparezcan así; si alguien los desactivó a mano, se respeta.
estado() { timeout 30 gh api "repos/$REPO/actions/workflows/$1" --jq .state 2> /dev/null; }
activa() { case "${2:-$(estado "$1")}" in active|disabled_inactivity) timeout 30 gh workflow enable "$1" -R "$REPO" > /dev/null 2>&1 || echo "no se pudo mantener activo $1" ;; esac; }
activa vigia.yml; activa region.yml

debe=0; v=0; reg=0
sube() {
  [ $debe = 1 ] || return 0
  if publica; then debe=0; echo "$(date -u +%T) publicado $1"
  else echo "$(date -u +%T) no se pudo publicar; se reintenta"; fi
}
while :; do
  timeout 100 python3 "$AQUI/vivo.py" vivo.json nuevo.json 2> fallo.txt; r=$?
  if [ $r = 0 ]; then mv nuevo.json vivo.json; debe=1; [ ! -s fallo.txt ] || tail -n 2 fallo.txt
  elif [ $r != 3 ]; then echo "$(date -u +%T) no se pudo leer ($r): $(tail -n 1 fallo.txt)"; fi
  sube radar
  # el caudal va después y con tiempo límite: si la prensa no responde, el radar sigue igual
  if [ $((v % 4)) = 0 ]; then
    if timeout 50 python3 "$AQUI/rio.py" rio.json rio.nuevo $([ $((v % 12)) = 0 ] && echo todo) 2> fallo.txt; then mv rio.nuevo rio.json; debe=1
    else echo "$(date -u +%T) sin lectura del caudal oficial"; fi
    [ ! -s fallo.txt ] || tail -n 3 fallo.txt
    sube caudal
  fi
  v=$((v + 1))
  if [ $(($(date +%s) / 600)) != $reg ]; then
    if timeout 30 gh workflow run region.yml -R "$REPO" --ref main > /dev/null 2> fallo.txt; then reg=$(($(date +%s) / 600)); echo "$(date -u +%T) cálculo regional lanzado"
    else echo "$(date -u +%T) no se pudo lanzar el cálculo regional: $(tail -n 1 fallo.txt)"; activa region.yml; fi
  fi
  n=$(date +%s)
  if [ "$n" -ge "$fin" ]; then echo "Llegó la fecha de término: $FIN"; sigue=no; break; fi
  e=$(estado vigia.yml)
  case "$e" in
    disabled_inactivity) activa vigia.yml "$e" ;;
    disabled*) echo 'El flujo vigia está desactivado: se detiene'; sigue=no; break ;;
  esac
  [ "$n" -ge "$tope" ] && break
  sleep $((PASO - (n - ini) % PASO))
done
echo "sigue=$sigue" >> "${GITHUB_OUTPUT:-/dev/null}"
