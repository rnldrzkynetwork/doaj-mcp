import os
from urllib.parse import quote

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("doaj", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
BASE = "https://doaj.org/api/search"
HEADERS = {"User-Agent": "doaj-mcp/1.0"}


def _cari(jenis: str, kata_kunci: str, jumlah: int) -> dict:
    r = httpx.get(
        f"{BASE}/{jenis}/{quote(kata_kunci, safe=':')}",
        params={"page": 1, "pageSize": jumlah},
        headers=HEADERS,
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def _tautan(b: dict):
    links = b.get("link") or []
    return links[0].get("url") if links else None


@mcp.tool()
def cari_jurnal_doaj(kata_kunci: str, jumlah: int = 5) -> dict:
    """Cari jurnal open access di DOAJ. Bisa memakai sintaks Lucene, misalnya: bibjson.language.name:Arabic"""
    data = _cari("journals", kata_kunci, jumlah)
    hasil = []
    for item in data.get("results", []):
        b = item.get("bibjson", {})
        penerbit = b.get("publisher") or {}
        hasil.append({
            "judul": b.get("title"),
            "penerbit": penerbit.get("name"),
            "negara": penerbit.get("country"),
            "bahasa": b.get("language"),
            "issn": [i.get("id") for i in (b.get("identifier") or []) if str(i.get("type", "")).lower().startswith("issn")],
            "tautan": _tautan(b),
        })
    return {"total": data.get("total"), "hasil": hasil}


@mcp.tool()
def cari_artikel_doaj(kata_kunci: str, jumlah: int = 5) -> dict:
    """Cari artikel open access di DOAJ. Bisa memakai sintaks Lucene."""
    data = _cari("articles", kata_kunci, jumlah)
    hasil = []
    for item in data.get("results", []):
        b = item.get("bibjson", {})
        doi = [i.get("id") for i in (b.get("identifier") or []) if str(i.get("type", "")).lower() == "doi"]
        hasil.append({
            "judul": b.get("title"),
            "tahun": b.get("year"),
            "jurnal": (b.get("journal") or {}).get("title"),
            "doi": doi[0] if doi else None,
            "tautan": _tautan(b),
        })
    return {"total": data.get("total"), "hasil": hasil}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
