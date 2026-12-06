#!/bin/bash
# Push the current revision to the registry and print the digest its
# image-revisions.json row must carry (D5, docs/build-container.md).
#
#     docker/build-image.sh && docker/push-image.sh
#
# The digest is what run.sh pulls and checks, so the push is not done
# until it is recorded in the row and committed. Only the revision a
# tree pins is pushed; a superseded revision is deleted, not archived.
set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
manifest() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$here/image-revisions.json" "$1"; }
rev=${DUE_IMAGE_REV:-$(manifest current)}
tag="due-build:$(manifest xpack)-r$rev"
registry=$(manifest registry)

have=$(docker image inspect "$tag" --format '{{index .Config.Labels "due.image.recipe"}}')
want=$("$here/image-id.sh" recipe)
if [ "$have" != "$want" ]; then
    echo "$tag was built from a different recipe; rebuild it before pushing" >&2
    exit 2
fi

docker tag "$tag" "$registry:${tag#due-build:}"
docker push --quiet "$registry:${tag#due-build:}" >/dev/null
digest=$(docker image inspect "$tag" --format '{{range .RepoDigests}}{{println .}}{{end}}' |
         grep -F "$registry@" | head -1 | cut -d@ -f2)
[ -n "$digest" ] || { echo "push gave no digest for $tag" >&2; exit 2; }
echo "revisions.\"$rev\".digest = \"$digest\""
