"""Snapshot the two fixed-window TQL charts, including Neo's temporary JS asset."""

import re
from neo import session, url, root

for key in ("power", "water"):
    response = session.get(url + "/db/tql/bim-demo/tql/" + key + ".tql", timeout=15)
    response.raise_for_status()
    html = response.text
    asset = re.search('src="(/web/api/tql-assets/[^"]+)"', html)[1]
    script = session.get(url + asset, timeout=15)
    script.raise_for_status()
    assert "const _column_1=[" in script.text
    dest = root / ".cache/run/files/bim-demo/web"
    (dest / (key + ".js")).write_text(script.text)
    (dest / (key + ".html")).write_text(
        html.replace(asset, key + ".js").replace(
            '<body style="', '<body style="margin:0;overflow:hidden;'
        )
    )
