#!/usr/bin/env bash
# Un turno del lector: mira el radar cada PASO segundos durante MIN minutos y publica cada barrido nuevo en la rama "datos".
# Termina antes si llega FIN o si se desactiva el flujo vigia en GitHub. Lo llama .github/workflows/vigia.yml.
# Deja sigue=si en GITHUB_OUTPUT cuando corresponde lanzar otro turno.
set -u
AQUI=$(cd "$(dirname "$0")" && pwd)
PASO=${PASO:-120}
ini=$(date +%s); fin=$(date -d "$FIN" +%s) || exit 1
tope=$((ini + MIN * 60)); sigue=si

mkdir -p sal && cd sal && git init -q -b datos
git config user.name vigia; git config user.email vigia@users.noreply.github.com
git remote add o "$REMOTO"
for i in 1 2 3; do timeout 60 git fetch -q --depth 1 o datos && break; sleep $((i * 3)); done
git show FETCH_HEAD:vivo.json > vivo.json || rm -f vivo.json

publica() {  # una sola confirmación, sin historial
  git add vivo.json && timeout 60 git push -q -f o "$(git commit-tree "$(git write-tree)" -m datos)":refs/heads/datos
}

debe=0
while :; do
  timeout 100 python3 "$AQUI/vivo.py" vivo.json nuevo.json 2> fallo.txt; r=$?
  if [ $r = 0 ]; then mv nuevo.json vivo.json; debe=1
  elif [ $r != 3 ]; then echo "$(date -u +%T) no se pudo leer ($r): $(tail -n 1 fallo.txt)"; fi
  if [ $debe = 1 ]; then
    if publica; then debe=0; echo "$(date -u +%T) publicado"
    else echo "$(date -u +%T) no se pudo publicar; se reintenta"; fi
  fi
  n=$(date +%s)
  if [ "$n" -ge "$fin" ]; then echo "Llegó la fecha de término: $FIN"; sigue=no; break; fi
  case "$(timeout 30 gh api "repos/$REPO/actions/workflows/vigia.yml" --jq .state 2> /dev/null)" in
    disabled*) echo 'El flujo vigia está desactivado: se detiene'; sigue=no; break ;;
  esac
  [ "$n" -ge "$tope" ] && break
  sleep $((PASO - (n - ini) % PASO))
done
echo "sigue=$sigue" >> "${GITHUB_OUTPUT:-/dev/null}"
