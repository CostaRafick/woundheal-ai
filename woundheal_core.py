"""
Motor principal do LATOX WoundHeal Desktop (100% Python).
Responsável por:
- Processamento de imagem otimizado com cache LRU (uso mínimo de RAM mesmo com centenas de fotos)
- Cálculo automático de área (Textura/Bordas, Intensidade e Polígonos Manuais)
- Exportação formatada para Excel (.xlsx) e CSV (padrão PT-BR)
"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import uuid
import zipfile
from collections import OrderedDict
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image, ImageOps


MAX_DIM_PROCESSAMENTO = 1000
MAX_CACHE_IMAGENS_RAM = 10

APP_VERSION = "1.0.0"
GITHUB_REPO = "CostaRafick/woundheal-ai"
GITHUB_RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
GITHUB_RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"


def resource_path(rel_path: str) -> str:
    """Resolve caminhos de assets tanto em desenvolvimento quanto empacotado via PyInstaller."""
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, rel_path)


def obter_pasta_dados_local() -> Path:
    """Retorna diretório local do aplicativo (Windows, macOS e Linux) para cache, autosave e preferências."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
        pasta = Path(base) / "LATOX_WoundHeal"
    elif sys.platform == "darwin":
        pasta = Path.home() / "Library" / "Application Support" / "LATOX_WoundHeal"
    else:
        xdg = os.environ.get("XDG_DATA_HOME")
        base = Path(xdg) if xdg else (Path.home() / ".local" / "share")
        pasta = base / "LATOX_WoundHeal"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


VERSAO_TUTORIAL_ATUAL = 2

PREFERENCIAS_PADRAO = {
    "tema_escuro": False,
    "tutorial_visto": False,
    "tutorial_versao": 0,
    "versao_ignorada": "",
}


def obter_caminho_preferencias() -> Path:
    """Retorna o caminho do arquivo JSON de preferências locais do usuário."""
    return obter_pasta_dados_local() / "user_preferences.json"


def carregar_preferencias_usuario() -> dict:
    """
    Carrega as preferências locais do usuário (modo escuro, 1º acesso e versão ignorada).
    Se o arquivo ainda não existir (primeira vez que o usuário abre o app neste PC),
    retorna tutorial_visto=False.
    """
    prefs = dict(PREFERENCIAS_PADRAO)
    caminho = obter_caminho_preferencias()
    if not caminho.is_file():
        return prefs
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        if isinstance(dados, dict):
            prefs["tema_escuro"] = bool(dados.get("tema_escuro", False))
            prefs["tutorial_visto"] = bool(dados.get("tutorial_visto", False))
            prefs["tutorial_versao"] = int(dados.get("tutorial_versao", 0))
            prefs["versao_ignorada"] = str(dados.get("versao_ignorada", "") or "").strip()
    except Exception:
        pass
    return prefs


def salvar_preferencias_usuario(prefs: dict) -> None:
    """Salva as preferências do usuário de forma atômica no diretório de dados local."""
    caminho = obter_caminho_preferencias()
    dados = {
        "tema_escuro": bool(prefs.get("tema_escuro", False)),
        "tutorial_visto": bool(prefs.get("tutorial_visto", False)),
        "tutorial_versao": int(prefs.get("tutorial_versao", 0)),
        "versao_ignorada": str(prefs.get("versao_ignorada", "") or "").strip(),
    }
    try:
        tmp = caminho.with_suffix(".tmp")
        tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, caminho)
    except Exception:
        pass


def parsear_versao(tag: str) -> Tuple[int, ...]:
    """Converte strings de versão como 'v1.2.3' ou '1.2' em tupla numérica comparável."""
    limpa = str(tag or "").strip().lstrip("vV")
    nums = [int(n) for n in re.findall(r"\d+", limpa)]
    return tuple(nums) if nums else (0,)


def versao_eh_mais_nova(versao_remota: str, versao_atual: str = APP_VERSION) -> bool:
    """Retorna True se versao_remota for estritamente maior que versao_atual."""
    v_rem = list(parsear_versao(versao_remota))
    v_atu = list(parsear_versao(versao_atual))
    tam = max(len(v_rem), len(v_atu))
    v_rem.extend([0] * (tam - len(v_rem)))
    v_atu.extend([0] * (tam - len(v_atu)))
    return tuple(v_rem) > tuple(v_atu)


def selecionar_url_download_sistema(
    assets: List[dict],
    html_url: str = GITHUB_RELEASES_URL,
    plataforma: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Escolhe automaticamente o instalador/executável mais adequado ao sistema operacional
    (Windows .exe, macOS .dmg/.zip, Linux .AppImage/.tar.gz) a partir dos assets do GitHub Release.
    """
    plat = plataforma or sys.platform
    itens = [
        (str(a.get("name", "")), str(a.get("browser_download_url", "")))
        for a in (assets or [])
        if isinstance(a, dict) and a.get("browser_download_url")
    ]

    if plat == "win32":
        regras = [
            lambda n: n.endswith(".exe"),
            lambda n: "windows" in n and n.endswith(".zip"),
        ]
    elif plat == "darwin":
        regras = [
            lambda n: n.endswith(".dmg"),
            lambda n: ("mac" in n or "darwin" in n or "osx" in n) and n.endswith(".zip"),
        ]
    else:
        regras = [
            lambda n: n.endswith(".appimage"),
            lambda n: "linux" in n and (n.endswith(".tar.gz") or n.endswith(".zip")),
            lambda n: n.endswith(".tar.gz"),
        ]

    for regra in regras:
        for nome, url in itens:
            if regra(nome.lower()):
                return url, nome

    return html_url or GITHUB_RELEASES_URL, ""


def verificar_atualizacao_github(
    versao_atual: str = APP_VERSION,
    api_url: str = GITHUB_RELEASES_API,
    timeout: float = 5.0,
) -> Optional[dict]:
    """
    Consulta a API pública de Releases do GitHub sem travar o aplicativo.
    Retorna um dicionário com detalhes da nova versão quando houver atualização,
    ou None caso o app já esteja atualizado ou o computador esteja offline.
    """
    req = urllib.request.Request(
        api_url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"LATOX-WoundHeal/{versao_atual}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            dados = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None

    if not isinstance(dados, dict) or dados.get("draft") or dados.get("prerelease"):
        return None

    tag_raw = str(dados.get("tag_name") or "").strip()
    versao_nova = tag_raw.lstrip("vV")
    if not versao_nova or not versao_eh_mais_nova(versao_nova, versao_atual):
        return None

    html_url = str(dados.get("html_url") or GITHUB_RELEASES_URL)
    url_download, nome_arquivo = selecionar_url_download_sistema(
        dados.get("assets") or [], html_url=html_url
    )
    notas = str(dados.get("body") or "").strip()
    titulo = str(dados.get("name") or f"LATOX WoundHeal v{versao_nova}").strip()

    return {
        "versao_atual": versao_atual,
        "versao_nova": versao_nova,
        "titulo": titulo,
        "notas": notas,
        "url_download": url_download,
        "nome_arquivo": nome_arquivo,
        "url_pagina": html_url,
    }


@dataclass
class PhotoFolder:
    """Pasta/Grupo de organização de fotos estilo camadas do Adobe Photoshop."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    nome: str = "Grupo 1"
    parent_id: Optional[str] = None
    expandido: bool = True
    posicao: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PhotoFolder":
        pid = data.get("parent_id")
        return cls(
            id=str(data.get("id") or uuid.uuid4().hex[:12]),
            nome=str(data.get("nome") or "Grupo"),
            parent_id=str(pid) if pid else None,
            expandido=bool(data.get("expandido", True)),
            posicao=int(data.get("posicao", 0)),
        )


@dataclass
class ImageRecord:
    """Representa uma imagem do ensaio e seus metadados/parâmetros leves em memória."""

    id: str
    filename: str
    source_path: str
    orig_w_real: int = 0
    orig_h_real: int = 0
    proc_w: int = 0
    proc_h: int = 0
    fator_redim: float = 1.0

    # Organização em grupos/pastas estilo Photoshop
    folder_id: Optional[str] = None
    posicao: int = 0

    # Parâmetros de detecção por imagem
    modo: str = "textura"  # "textura" | "intensidade" | "manual"
    sensibilidade: int = 0  # 0 = Automático, 1..255 = ajuste fino
    usar_mascara_ocular: bool = True
    inverter_intensidade: bool = False
    # Lista de polígonos normalizados [(x_norm, y_norm), ...] em [0..1]
    poligonos: List[List[Tuple[float, float]]] = field(default_factory=list)

    # Resultado calculado, status de validação (checklist) e metadados da tabela
    analise_ok: bool = False
    area_calculada_um2: float = 0.0
    area_manual_tabela_um2: Optional[float] = None
    grupo: str = ""
    poco: str = ""
    tempo_h: Optional[float] = None
    observacoes: str = ""

    @property
    def area_final_um2(self) -> float:
        if self.area_manual_tabela_um2 is not None:
            return float(self.area_manual_tabela_um2)
        return float(self.area_calculada_um2)

    def to_dict(self) -> dict:
        d = asdict(self)
        # Converte tuplas de polígonos em listas serializáveis para JSON
        d["poligonos"] = [[[float(x), float(y)] for x, y in poly] for poly in self.poligonos]
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "ImageRecord":
        polys_raw = data.get("poligonos", [])
        polys: List[List[Tuple[float, float]]] = [
            [(float(pt[0]), float(pt[1])) for pt in poly if len(pt) == 2]
            for poly in polys_raw
        ]
        tempo_val = data.get("tempo_h")
        if tempo_val is not None and tempo_val != "":
            try:
                tempo_val = float(tempo_val)
            except (TypeError, ValueError):
                tempo_val = None
        else:
            tempo_val = None

        area_tab = data.get("area_manual_tabela_um2")
        if area_tab is not None and area_tab != "":
            try:
                area_tab = float(area_tab)
            except (TypeError, ValueError):
                area_tab = None
        else:
            area_tab = None

        fid = data.get("folder_id")
        return cls(
            id=str(data.get("id") or uuid.uuid4().hex[:12]),
            filename=str(data.get("filename", "imagem.png")),
            source_path=str(data.get("source_path", "")),
            orig_w_real=int(data.get("orig_w_real", 0)),
            orig_h_real=int(data.get("orig_h_real", 0)),
            proc_w=int(data.get("proc_w", 0)),
            proc_h=int(data.get("proc_h", 0)),
            fator_redim=float(data.get("fator_redim", 1.0)),
            folder_id=str(fid) if fid else None,
            posicao=int(data.get("posicao", 0)),
            modo=str(data.get("modo", "textura")),
            sensibilidade=int(data.get("sensibilidade", 0)),
            usar_mascara_ocular=bool(data.get("usar_mascara_ocular", True)),
            inverter_intensidade=bool(data.get("inverter_intensidade", False)),
            poligonos=polys,
            analise_ok=bool(data.get("analise_ok", False)),
            area_calculada_um2=float(data.get("area_calculada_um2", 0.0)),
            area_manual_tabela_um2=area_tab,
            grupo=str(data.get("grupo", "")),
            poco=str(data.get("poco", "")),
            tempo_h=tempo_val,
            observacoes=str(data.get("observacoes", "")),
        )


@dataclass
class ExtraTableRow:
    """Linha adicional inserida manualmente pelo usuário diretamente na tabela."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    analise_ok: bool = False
    arquivo: str = "Entrada Manual"
    grupo: str = ""
    poco: str = ""
    tempo_h: Optional[float] = None
    area_um2: float = 0.0
    observacoes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ExtraTableRow":
        t_val = data.get("tempo_h")
        if t_val is not None and t_val != "":
            try:
                t_val = float(t_val)
            except (TypeError, ValueError):
                t_val = None
        else:
            t_val = None
        return cls(
            id=str(data.get("id") or uuid.uuid4().hex[:12]),
            analise_ok=bool(data.get("analise_ok", False)),
            arquivo=str(data.get("arquivo", "Entrada Manual")),
            grupo=str(data.get("grupo", "")),
            poco=str(data.get("poco", "")),
            tempo_h=t_val,
            area_um2=float(data.get("area_um2", 0.0) or 0.0),
            observacoes=str(data.get("observacoes", "")),
        )


class ImageMemoryCache:
    """Cache LRU limitado para manter consumo de RAM baixo independentemente do nº de fotos."""

    def __init__(self, max_items: int = MAX_CACHE_IMAGENS_RAM) -> None:
        self.max_items = max_items
        self._cache: "OrderedDict[str, Tuple[np.ndarray, np.ndarray]]" = OrderedDict()

    def limpar(self) -> None:
        self._cache.clear()

    def remover(self, record_id: str) -> None:
        self._cache.pop(record_id, None)

    def obter_arrays(self, rec: ImageRecord) -> Tuple[np.ndarray, np.ndarray]:
        """
        Retorna (img_rgb_otimizada, img_gray_otimizada) redimensionadas até MAX_DIM_PROCESSAMENTO.
        Atualiza dimensões reais e fator_redim no ImageRecord.
        """
        if rec.id in self._cache:
            self._cache.move_to_end(rec.id)
            return self._cache[rec.id]

        if not os.path.exists(rec.source_path):
            raise FileNotFoundError(f"Arquivo de imagem não encontrado: {rec.source_path}")

        with Image.open(rec.source_path) as pil_raw:
            pil_corrigida = ImageOps.exif_transpose(pil_raw)
            orig_w, orig_h = pil_corrigida.size
            fator = 1.0
            if orig_w > MAX_DIM_PROCESSAMENTO or orig_h > MAX_DIM_PROCESSAMENTO:
                if orig_w >= orig_h:
                    novo_w = MAX_DIM_PROCESSAMENTO
                    novo_h = max(1, int(round(orig_h * (MAX_DIM_PROCESSAMENTO / orig_w))))
                    fator = MAX_DIM_PROCESSAMENTO / orig_w
                else:
                    novo_h = MAX_DIM_PROCESSAMENTO
                    novo_w = max(1, int(round(orig_w * (MAX_DIM_PROCESSAMENTO / orig_h))))
                    fator = MAX_DIM_PROCESSAMENTO / orig_h
                pil_redim = pil_corrigida.resize((novo_w, novo_h), Image.Resampling.LANCZOS)
            else:
                pil_redim = pil_corrigida.copy()

            pil_rgb = pil_redim.convert("RGB")
            pil_gray = pil_redim.convert("L")
            arr_rgb = np.array(pil_rgb, dtype=np.uint8)
            arr_gray = np.array(pil_gray, dtype=np.uint8)

        rec.orig_w_real = orig_w
        rec.orig_h_real = orig_h
        rec.proc_h, rec.proc_w = arr_gray.shape[:2]
        rec.fator_redim = fator

        self._cache[rec.id] = (arr_rgb, arr_gray)
        while len(self._cache) > self.max_items:
            self._cache.popitem(last=False)

        return arr_rgb, arr_gray


def processar_imagem_ferida(
    rec: ImageRecord,
    escala_px_por_um: float,
    cache: ImageMemoryCache,
    poligono_em_desenho: Optional[List[Tuple[float, float]]] = None,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """
    Executa a detecção automática ou manual na imagem selecionada.
    Retorna:
      - img_rgb_original: array RGB (H, W, 3)
      - img_rgb_overlay: array RGB (H, W, 3) com contorno e preenchimento suave da área
      - area_um2: área calculada em µm²
    """
    escala_segura = max(float(escala_px_por_um), 1e-6)
    img_rgb, img_gray = cache.obter_arrays(rec)
    h, w = img_gray.shape[:2]
    fator_conversao = (1.0 / (escala_segura * rec.fator_redim)) ** 2

    overlay = img_rgb.copy()
    area_um2 = 0.0

    if rec.modo == "manual":
        mascara_total = np.zeros((h, w), dtype=np.uint8)
        for poly in rec.poligonos:
            if len(poly) >= 3:
                pts = np.array(
                    [[int(round(x * w)), int(round(y * h))] for x, y in poly],
                    dtype=np.int32,
                )
                cv2.fillPoly(mascara_total, [pts], 255)

        area_pixels = float(np.count_nonzero(mascara_total))
        area_um2 = round(area_pixels * fator_conversao, 2)

        if area_pixels > 0:
            camada_cor = overlay.copy()
            camada_cor[mascara_total > 0] = (235, 52, 52)
            overlay = cv2.addWeighted(camada_cor, 0.35, overlay, 0.65, 0)
            contornos_man, _ = cv2.findContours(
                mascara_total, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            cv2.drawContours(overlay, contornos_man, -1, (220, 38, 38), 2, cv2.LINE_AA)

        # Desenha prévia dos vértices em aberto caso o usuário esteja clicando um novo polígono
        if poligono_em_desenho:
            pts_abertos = [
                (int(round(x * w)), int(round(y * h))) for x, y in poligono_em_desenho
            ]
            for i in range(len(pts_abertos) - 1):
                cv2.line(overlay, pts_abertos[i], pts_abertos[i + 1], (255, 180, 0), 2, cv2.LINE_AA)
            for idx_pt, pt in enumerate(pts_abertos):
                cor_pt = (16, 185, 129) if idx_pt == 0 else (255, 80, 80)
                raio = 6 if idx_pt == 0 else 4
                cv2.circle(overlay, pt, raio, cor_pt, -1, cv2.LINE_AA)
                cv2.circle(overlay, pt, raio + 1, (255, 255, 255), 1, cv2.LINE_AA)

    else:
        # 1. Máscara de segurança para borda escura da ocular ("binóculo")
        if rec.usar_mascara_ocular:
            img_blur_forte = cv2.GaussianBlur(img_gray, (31, 31), 0)
            _, mascara_campo = cv2.threshold(img_blur_forte, 40, 255, cv2.THRESH_BINARY)
            contornos_campo, _ = cv2.findContours(
                mascara_campo, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            mascara_campo_limpo = np.zeros_like(img_gray)
            if contornos_campo:
                maior_campo = max(contornos_campo, key=cv2.contourArea)
                cv2.drawContours(
                    mascara_campo_limpo, [maior_campo], -1, 255, thickness=cv2.FILLED
                )
                # Só aplica erosão de borda se realmente houver borda escura de ocular significativa
                razao_campo = float(np.count_nonzero(mascara_campo_limpo)) / float(h * w)
                if razao_campo < 0.97:
                    kernel_encolher = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45))
                    mascara_campo_limpo = cv2.erode(
                        mascara_campo_limpo, kernel_encolher, iterations=1
                    )
        else:
            mascara_campo_limpo = np.full_like(img_gray, 255)

        # 2. Segmentação automática da ferida
        img_blur_celulas = cv2.GaussianBlur(img_gray, (5, 5), 0)

        if rec.modo == "textura":
            limiar_inf = rec.sensibilidade if rec.sensibilidade > 0 else 15
            bordas = cv2.Canny(img_blur_celulas, limiar_inf, min(255, limiar_inf * 3))
            kernel_textura = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
            massa_celulas = cv2.dilate(bordas, kernel_textura, iterations=2)
            massa_celulas = cv2.morphologyEx(
                massa_celulas, cv2.MORPH_CLOSE, kernel_textura, iterations=2
            )
            mascara_ferida = cv2.bitwise_not(massa_celulas)
        else:
            if rec.sensibilidade == 0:
                _, threshold = cv2.threshold(
                    img_blur_celulas, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
                )
            else:
                _, threshold = cv2.threshold(
                    img_blur_celulas, rec.sensibilidade, 255, cv2.THRESH_BINARY
                )
            if rec.inverter_intensidade:
                threshold = cv2.bitwise_not(threshold)
            kernel_morf = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
            fechamento = cv2.morphologyEx(
                threshold, cv2.MORPH_CLOSE, kernel_morf, iterations=3
            )
            mascara_ferida = cv2.bitwise_not(fechamento)

        mascara_ferida_final = cv2.bitwise_and(mascara_ferida, mascara_campo_limpo)
        contornos, _ = cv2.findContours(
            mascara_ferida_final, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        if contornos:
            maior_contorno = max(contornos, key=cv2.contourArea)
            area_pixels_otim = float(cv2.contourArea(maior_contorno))
            area_um2 = round(area_pixels_otim * fator_conversao, 2)

            mascara_maior = np.zeros_like(img_gray)
            cv2.drawContours(mascara_maior, [maior_contorno], -1, 255, thickness=cv2.FILLED)
            camada_cor = overlay.copy()
            camada_cor[mascara_maior > 0] = (239, 68, 68)
            overlay = cv2.addWeighted(camada_cor, 0.24, overlay, 0.76, 0)
            cv2.drawContours(overlay, [maior_contorno], -1, (220, 38, 38), 3, cv2.LINE_AA)

    rec.area_calculada_um2 = area_um2
    return img_rgb, overlay, area_um2


class AssaySession:
    """Gerencia todo o projeto do ensaio (imagens, escala, tabela, salvamento .latox e exportação)."""

    def __init__(self) -> None:
        self.session_uid: str = uuid.uuid4().hex[:10]
        self.titulo_ensaio: str = "Novo Ensaio de Migração"
        self.escala_px_por_um: float = 0.5
        self.pastas: List[PhotoFolder] = []
        self.imagens: List[ImageRecord] = []
        self.linhas_extras: List[ExtraTableRow] = []
        self.arquivo_sessao_atual: Optional[str] = None
        self.modificado: bool = False
        self.cache = ImageMemoryCache()

    def limpar_novo_ensaio(self) -> None:
        self.session_uid = uuid.uuid4().hex[:10]
        self.titulo_ensaio = "Novo Ensaio de Migração"
        self.escala_px_por_um = 0.5
        self.pastas.clear()
        self.imagens.clear()
        self.linhas_extras.clear()
        self.arquivo_sessao_atual = None
        self.modificado = False
        self.cache.limpar()

    def _proxima_posicao_filho(self, parent_id: Optional[str]) -> int:
        pos_pastas = [p.posicao for p in self.pastas if p.parent_id == parent_id]
        pos_imgs = [im.posicao for im in self.imagens if im.folder_id == parent_id]
        todas = pos_pastas + pos_imgs
        return (max(todas) + 1) if todas else 0

    def _gerar_nome_pasta_padrao(self) -> str:
        existentes = {p.nome.strip().lower() for p in self.pastas}
        idx = 1
        while f"grupo {idx}" in existentes:
            idx += 1
        return f"Grupo {idx}"

    def criar_pasta(
        self, nome: Optional[str] = None, parent_id: Optional[str] = None
    ) -> PhotoFolder:
        pasta = PhotoFolder(
            id=uuid.uuid4().hex[:12],
            nome=(nome or "").strip() or self._gerar_nome_pasta_padrao(),
            parent_id=parent_id,
            expandido=True,
            posicao=self._proxima_posicao_filho(parent_id),
        )
        self.pastas.append(pasta)
        self.modificado = True
        return pasta

    def renomear_pasta(self, folder_id: str, novo_nome: str) -> Optional[str]:
        limpo = novo_nome.strip()
        if not limpo:
            return None
        pasta = next((p for p in self.pastas if p.id == folder_id), None)
        if not pasta:
            return None
        pasta.nome = limpo
        self.modificado = True
        return limpo

    def renomear_imagem(self, record_id: str, novo_nome: str) -> Optional[str]:
        limpo = novo_nome.strip()
        if not limpo:
            return None
        rec = next((im for im in self.imagens if im.id == record_id), None)
        if not rec:
            return None
        rec.filename = limpo
        self.modificado = True
        return limpo

    def obter_subpastas_recursivas(self, folder_id: str) -> List[str]:
        """Retorna lista contendo folder_id e todos os IDs de subpastas descendentes."""
        resultado = [folder_id]
        fila = [folder_id]
        while fila:
            atual = fila.pop(0)
            filhos = [p.id for p in self.pastas if p.parent_id == atual]
            resultado.extend(filhos)
            fila.extend(filhos)
        return resultado

    def contar_imagens_na_pasta(self, folder_id: str) -> int:
        ids_familia = set(self.obter_subpastas_recursivas(folder_id))
        return sum(1 for im in self.imagens if im.folder_id in ids_familia)

    def contar_progresso_na_pasta(self, folder_id: str) -> Tuple[int, int]:
        """Retorna (qtd_analise_ok, qtd_total) das imagens dentro da pasta e subpastas."""
        ids_familia = set(self.obter_subpastas_recursivas(folder_id))
        imgs = [im for im in self.imagens if im.folder_id in ids_familia]
        return (sum(1 for im in imgs if im.analise_ok), len(imgs))

    def agrupar_selecao_em_pasta(
        self,
        ids_imagens: List[str],
        ids_pastas: Optional[List[str]] = None,
        nome_pasta: Optional[str] = None,
    ) -> PhotoFolder:
        """
        Agrupa fotos e/ou pastas selecionadas dentro de uma nova pasta (estilo Ctrl+G do Photoshop),
        posicionando a nova pasta exatamente onde estava o primeiro item selecionado.
        """
        ids_pastas_set = set(ids_pastas or [])
        ids_imgs_set = set(ids_imagens)

        # Determina pasta-mãe e posição inicial com base no primeiro item selecionado
        parent_alvo: Optional[str] = None
        pos_alvo: int = self._proxima_posicao_filho(None)

        primeiro_img = next((im for im in self.imagens if im.id in ids_imgs_set), None)
        primeiro_pst = next((p for p in self.pastas if p.id in ids_pastas_set), None)
        if primeiro_img is not None:
            parent_alvo = primeiro_img.folder_id
            pos_alvo = primeiro_img.posicao
        elif primeiro_pst is not None:
            parent_alvo = primeiro_pst.parent_id
            pos_alvo = primeiro_pst.posicao

        # Evita ciclo caso parent_alvo esteja entre as pastas agrupadas
        if parent_alvo in ids_pastas_set:
            parent_alvo = None

        nova_pasta = PhotoFolder(
            id=uuid.uuid4().hex[:12],
            nome=(nome_pasta or "").strip() or self._gerar_nome_pasta_padrao(),
            parent_id=parent_alvo,
            expandido=True,
            posicao=pos_alvo,
        )
        self.pastas.append(nova_pasta)

        ordem_interna = 0
        for p in self.pastas:
            if p.id in ids_pastas_set and p.id != nova_pasta.id:
                # Não move ancestrais para dentro de si mesmos
                descendentes = set(self.obter_subpastas_recursivas(p.id))
                if parent_alvo not in descendentes:
                    p.parent_id = nova_pasta.id
                    p.posicao = ordem_interna
                    ordem_interna += 1

        for im in self.imagens:
            if im.id in ids_imgs_set:
                # Se a pasta atual da imagem já foi movida inteira para o grupo, mantém hierarquia interna
                if im.folder_id not in ids_pastas_set:
                    im.folder_id = nova_pasta.id
                    im.posicao = ordem_interna
                    ordem_interna += 1

        self.reordenar_pela_hierarquia()
        self.modificado = True
        return nova_pasta

    def desagrupar_pasta(self, folder_id: str) -> None:
        """Desfaz a pasta (estilo Ctrl+Shift+G do Photoshop), mantendo suas fotos/subpastas no nível acima."""
        pasta = next((p for p in self.pastas if p.id == folder_id), None)
        if not pasta:
            return
        pai = pasta.parent_id
        pos_base = pasta.posicao

        filhos_pastas = sorted(
            [p for p in self.pastas if p.parent_id == folder_id], key=lambda x: x.posicao
        )
        filhos_imgs = sorted(
            [im for im in self.imagens if im.folder_id == folder_id], key=lambda x: x.posicao
        )
        n_filhos = len(filhos_pastas) + len(filhos_imgs)

        # Abre espaço nos irmãos do nível pai
        for p in self.pastas:
            if p.parent_id == pai and p.id != folder_id and p.posicao > pos_base:
                p.posicao += max(0, n_filhos - 1)
        for im in self.imagens:
            if im.folder_id == pai and im.posicao > pos_base:
                im.posicao += max(0, n_filhos - 1)

        filhos_mistos = sorted(
            [("p", p.posicao, p) for p in filhos_pastas]
            + [("i", im.posicao, im) for im in filhos_imgs],
            key=lambda t: t[1],
        )
        for desloc, (tipo, _, obj) in enumerate(filhos_mistos):
            if tipo == "p":
                obj.parent_id = pai
            else:
                obj.folder_id = pai
            obj.posicao = pos_base + desloc

        self.pastas = [p for p in self.pastas if p.id != folder_id]
        self.reordenar_pela_hierarquia()
        self.modificado = True

    def remover_pasta_e_conteudo(self, folder_id: str) -> None:
        ids_rem = set(self.obter_subpastas_recursivas(folder_id))
        for im in self.imagens:
            if im.folder_id in ids_rem:
                self.cache.remover(im.id)
        self.imagens = [im for im in self.imagens if im.folder_id not in ids_rem]
        self.pastas = [p for p in self.pastas if p.id not in ids_rem]
        self.reordenar_pela_hierarquia()
        self.modificado = True

    def obter_filhos_ordenados(self, parent_id: Optional[str]) -> List[Tuple[str, object]]:
        """Retorna lista mista [('pasta', PhotoFolder) | ('imagem', ImageRecord)] ordenada por posicao."""
        itens: List[Tuple[int, int, str, object]] = []
        for idx, p in enumerate(self.pastas):
            if p.parent_id == parent_id:
                itens.append((p.posicao, idx, "pasta", p))
        for idx, im in enumerate(self.imagens):
            if im.folder_id == parent_id:
                itens.append((im.posicao, len(self.pastas) + idx, "imagem", im))
        itens.sort(key=lambda t: (t[0], t[1]))
        return [(tipo, obj) for _, _, tipo, obj in itens]

    def reordenar_pela_hierarquia(self) -> None:
        """Atualiza self.imagens e self.pastas seguindo a ordem visual exata da árvore."""
        ids_pastas_validos = {p.id for p in self.pastas}
        for p in self.pastas:
            if p.parent_id not in ids_pastas_validos or p.parent_id == p.id:
                p.parent_id = None
        for im in self.imagens:
            if im.folder_id not in ids_pastas_validos:
                im.folder_id = None

        imagens_ordenadas: List[ImageRecord] = []
        pastas_ordenadas: List[PhotoFolder] = []
        visitadas = set()

        def percorrer(pid: Optional[str]) -> None:
            filhos = self.obter_filhos_ordenados(pid)
            for pos_norm, (tipo, obj) in enumerate(filhos):
                obj.posicao = pos_norm
                if tipo == "pasta":
                    if obj.id in visitadas:
                        continue
                    visitadas.add(obj.id)
                    pastas_ordenadas.append(obj)
                    percorrer(obj.id)
                else:
                    imagens_ordenadas.append(obj)

        percorrer(None)
        # Segurança caso alguma pasta órfã em ciclo não tenha sido visitada
        for p in self.pastas:
            if p.id not in visitadas:
                p.parent_id = None
                pastas_ordenadas.append(p)
        ids_imgs_vistos = {im.id for im in imagens_ordenadas}
        for im in self.imagens:
            if im.id not in ids_imgs_vistos:
                im.folder_id = None
                imagens_ordenadas.append(im)

        self.pastas = pastas_ordenadas
        self.imagens = imagens_ordenadas

    def adicionar_imagens(
        self, caminhos: List[str], folder_id: Optional[str] = None
    ) -> List[ImageRecord]:
        adicionadas: List[ImageRecord] = []
        nomes_existentes = {img.filename for img in self.imagens}
        pos_atual = self._proxima_posicao_filho(folder_id)
        for caminho in caminhos:
            if not os.path.isfile(caminho):
                continue
            nome_base = os.path.basename(caminho)
            nome_final = nome_base
            contador = 2
            while nome_final in nomes_existentes:
                raiz, ext = os.path.splitext(nome_base)
                nome_final = f"{raiz} ({contador}){ext}"
                contador += 1
            nomes_existentes.add(nome_final)

            rec = ImageRecord(
                id=uuid.uuid4().hex[:12],
                filename=nome_final,
                source_path=os.path.abspath(caminho),
                folder_id=folder_id,
                posicao=pos_atual,
            )
            pos_atual += 1
            processar_imagem_ferida(rec, self.escala_px_por_um, self.cache)
            self.imagens.append(rec)
            adicionadas.append(rec)

        if adicionadas:
            self.reordenar_pela_hierarquia()
            self.modificado = True
        return adicionadas

    def remover_imagem(self, record_id: str) -> None:
        self.imagens = [img for img in self.imagens if img.id != record_id]
        self.cache.remover(record_id)
        self.modificado = True

    def recalcular_todas_areas(self) -> None:
        for rec in self.imagens:
            try:
                processar_imagem_ferida(rec, self.escala_px_por_um, self.cache)
            except FileNotFoundError:
                pass
        self.modificado = True

    def construir_dataframe_tabela(self) -> pd.DataFrame:
        """Constrói DataFrame completo com status OK, colunas editáveis e Área (mm²)."""
        linhas = []
        for rec in self.imagens:
            linhas.append({
                "_tipo": "imagem",
                "_id": rec.id,
                "OK": bool(rec.analise_ok),
                "Arquivo": rec.filename,
                "Grupo / Tratamento": rec.grupo,
                "Poço / Réplica": rec.poco,
                "Tempo (h)": rec.tempo_h,
                "Área da Ferida (µm²)": rec.area_final_um2,
                "Observações": rec.observacoes,
            })
        for extra in self.linhas_extras:
            linhas.append({
                "_tipo": "extra",
                "_id": extra.id,
                "OK": bool(extra.analise_ok),
                "Arquivo": extra.arquivo,
                "Grupo / Tratamento": extra.grupo,
                "Poço / Réplica": extra.poco,
                "Tempo (h)": extra.tempo_h,
                "Área da Ferida (µm²)": extra.area_um2,
                "Observações": extra.observacoes,
            })

        colunas_base = [
            "_tipo",
            "_id",
            "OK",
            "Arquivo",
            "Grupo / Tratamento",
            "Poço / Réplica",
            "Tempo (h)",
            "Área da Ferida (µm²)",
            "Observações",
        ]
        df = pd.DataFrame(linhas, columns=colunas_base)
        if df.empty:
            df["Área da Ferida (mm²)"] = pd.Series(dtype=float)
            return df

        for col_s in ["Arquivo", "Grupo / Tratamento", "Poço / Réplica", "Observações"]:
            df[col_s] = df[col_s].fillna("").astype(str).str.strip()

        df["OK"] = df["OK"].fillna(False).astype(bool)
        df["Tempo (h)"] = pd.to_numeric(df["Tempo (h)"], errors="coerce")
        df["Área da Ferida (µm²)"] = pd.to_numeric(df["Área da Ferida (µm²)"], errors="coerce")
        df["Área da Ferida (mm²)"] = (df["Área da Ferida (µm²)"] / 1_000_000.0).round(4)

        return df[
            [
                "_tipo",
                "_id",
                "OK",
                "Arquivo",
                "Grupo / Tratamento",
                "Poço / Réplica",
                "Tempo (h)",
                "Área da Ferida (µm²)",
                "Área da Ferida (mm²)",
                "Observações",
            ]
        ]

    # ------------------------------------------------------------------
    # EXPORTAÇÃO EXCEL (.xlsx) E CSV
    # ------------------------------------------------------------------
    def exportar_excel(self, caminho_xlsx: str) -> None:
        df_full = self.construir_dataframe_tabela()
        colunas_export = [
            "Arquivo",
            "Grupo / Tratamento",
            "Poço / Réplica",
            "Tempo (h)",
            "Área da Ferida (µm²)",
            "Área da Ferida (mm²)",
            "Observações",
        ]
        df_dados = df_full[colunas_export] if not df_full.empty else pd.DataFrame(columns=colunas_export)

        with pd.ExcelWriter(caminho_xlsx, engine="openpyxl") as writer:
            df_dados.to_excel(writer, index=False, sheet_name="Resultados_Ensaio")
            _estilizar_aba_excel(writer.sheets["Resultados_Ensaio"])

    def exportar_csv_ptbr(self, caminho_csv: str) -> None:
        df_full = self.construir_dataframe_tabela()
        colunas_export = [
            "Arquivo",
            "Grupo / Tratamento",
            "Poço / Réplica",
            "Tempo (h)",
            "Área da Ferida (µm²)",
            "Área da Ferida (mm²)",
            "Observações",
        ]
        df_dados = df_full[colunas_export] if not df_full.empty else pd.DataFrame(columns=colunas_export)
        df_dados.to_csv(caminho_csv, index=False, sep=";", decimal=",", encoding="utf-8-sig")

    # ------------------------------------------------------------------
    # SALVAMENTO / ABERTURA DE SESSÃO PORTÁVEL (.latox) E AUTOSAVE
    # ------------------------------------------------------------------
    def _serializar_estado(self, mapa_arquivos_internos: Optional[Dict[str, str]] = None) -> dict:
        imagens_serializadas = []
        for rec in self.imagens:
            d = rec.to_dict()
            if mapa_arquivos_internos and rec.id in mapa_arquivos_internos:
                d["archive_member"] = mapa_arquivos_internos[rec.id]
            imagens_serializadas.append(d)

        return {
            "formato": "LATOX_WoundHeal_Session",
            "versao": "2.1",
            "salvo_em": datetime.now().isoformat(timespec="seconds"),
            "session_uid": self.session_uid,
            "titulo_ensaio": self.titulo_ensaio,
            "escala_px_por_um": self.escala_px_por_um,
            "pastas": [p.to_dict() for p in self.pastas],
            "imagens": imagens_serializadas,
            "linhas_extras": [e.to_dict() for e in self.linhas_extras],
        }

    def capturar_snapshot_memoria(self) -> dict:
        """Cria cópia leve em memória de todo o estado do ensaio para Desfazer/Refazer (Ctrl+Z / Ctrl+Y)."""
        return copy.deepcopy(
            {
                "titulo_ensaio": self.titulo_ensaio,
                "escala_px_por_um": self.escala_px_por_um,
                "pastas": [p.to_dict() for p in self.pastas],
                "imagens": [im.to_dict() for im in self.imagens],
                "linhas_extras": [e.to_dict() for e in self.linhas_extras],
            }
        )

    def restaurar_snapshot_memoria(self, snap: dict) -> None:
        """Restaura instantaneamente o estado em memória mantendo o cache LRU de imagens aquecido."""
        self.titulo_ensaio = str(snap.get("titulo_ensaio", "Novo Ensaio de Migração"))
        self.escala_px_por_um = float(snap.get("escala_px_por_um", 0.5))
        self.pastas = [PhotoFolder.from_dict(p) for p in snap.get("pastas", [])]
        self.imagens = [ImageRecord.from_dict(im) for im in snap.get("imagens", [])]
        self.reordenar_pela_hierarquia()
        self.linhas_extras = [ExtraTableRow.from_dict(x) for x in snap.get("linhas_extras", [])]
        self.modificado = True

    def salvar_sessao_latox(self, caminho_destino: str) -> None:
        """
        Salva pacote .latox autocontido (ZIP com imagens + manifest.json),
        permitindo reabrir o projeto em qualquer computador sem perder fotos ou ajustes.
        """
        caminho_abs = os.path.abspath(caminho_destino)
        mapa_internos: Dict[str, str] = {}

        with zipfile.ZipFile(caminho_abs, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            for rec in self.imagens:
                ext = os.path.splitext(rec.source_path)[1] or ".png"
                nome_interno = f"images/{rec.id}{ext.lower()}"
                if os.path.isfile(rec.source_path):
                    zf.write(rec.source_path, arcname=nome_interno)
                    mapa_internos[rec.id] = nome_interno

            manifesto = self._serializar_estado(mapa_internos)
            zf.writestr(
                "manifest.json",
                json.dumps(manifesto, ensure_ascii=False, indent=2).encode("utf-8"),
            )

        self.arquivo_sessao_atual = caminho_abs
        self.modificado = False
        self.limpar_autosave()

    def carregar_sessao_latox(self, caminho_origem: str) -> None:
        """Restaura sessão completa (.latox) extraindo as imagens para cache local seguro."""
        caminho_abs = os.path.abspath(caminho_origem)
        with zipfile.ZipFile(caminho_abs, mode="r") as zf:
            manifesto = json.loads(zf.read("manifest.json").decode("utf-8"))
            novo_uid = str(manifesto.get("session_uid") or uuid.uuid4().hex[:10])
            pasta_cache_sessao = (
                obter_pasta_dados_local() / "sessions_cache" / f"{novo_uid}_{uuid.uuid4().hex[:6]}"
            )
            pasta_cache_sessao.mkdir(parents=True, exist_ok=True)

            novas_imagens: List[ImageRecord] = []
            membros_zip = set(zf.namelist())

            for item in manifesto.get("imagens", []):
                rec = ImageRecord.from_dict(item)
                membro = item.get("archive_member")
                if membro and membro in membros_zip:
                    destino_img = pasta_cache_sessao / os.path.basename(membro)
                    with zf.open(membro) as src_f, open(destino_img, "wb") as dst_f:
                        shutil.copyfileobj(src_f, dst_f)
                    rec.source_path = str(destino_img)
                novas_imagens.append(rec)

        self.cache.limpar()
        self.session_uid = novo_uid
        self.titulo_ensaio = str(manifesto.get("titulo_ensaio", "Ensaio Carregado"))
        self.escala_px_por_um = float(manifesto.get("escala_px_por_um", 0.5))
        self.pastas = [PhotoFolder.from_dict(p) for p in manifesto.get("pastas", [])]
        for idx_im, im in enumerate(novas_imagens):
            if "posicao" not in manifesto.get("imagens", [{}])[idx_im]:
                im.posicao = idx_im
        self.imagens = novas_imagens
        self.reordenar_pela_hierarquia()
        self.linhas_extras = [
            ExtraTableRow.from_dict(x) for x in manifesto.get("linhas_extras", [])
        ]
        self.arquivo_sessao_atual = caminho_abs
        self.modificado = False

    # ------------------------------------------------------------------
    # AUTOSAVE DE RECUPERAÇÃO CONTRA QUEDAS / FECHAMENTO INESPERADO
    # ------------------------------------------------------------------
    @staticmethod
    def caminho_autosave() -> Path:
        return obter_pasta_dados_local() / "autosave_recovery.json"

    def salvar_autosave(self) -> None:
        if not self.imagens and not self.linhas_extras:
            self.limpar_autosave()
            return
        dados = self._serializar_estado()
        dados["arquivo_sessao_atual"] = self.arquivo_sessao_atual
        try:
            with open(self.caminho_autosave(), "w", encoding="utf-8") as f:
                json.dump(dados, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    @classmethod
    def existe_autosave_recuperavel(cls) -> Optional[dict]:
        arq = cls.caminho_autosave()
        if not arq.is_file():
            return None
        try:
            with open(arq, "r", encoding="utf-8") as f:
                dados = json.load(f)
            imgs_validas = [
                im for im in dados.get("imagens", []) if os.path.isfile(im.get("source_path", ""))
            ]
            if not imgs_validas and not dados.get("linhas_extras"):
                return None
            return dados
        except (OSError, json.JSONDecodeError):
            return None

    def restaurar_de_autosave(self, dados: dict) -> None:
        self.cache.limpar()
        self.session_uid = str(dados.get("session_uid") or uuid.uuid4().hex[:10])
        self.titulo_ensaio = str(dados.get("titulo_ensaio", "Ensaio Recuperado"))
        self.escala_px_por_um = float(dados.get("escala_px_por_um", 0.5))
        self.pastas = [PhotoFolder.from_dict(p) for p in dados.get("pastas", [])]
        self.imagens = [
            ImageRecord.from_dict(im)
            for im in dados.get("imagens", [])
            if os.path.isfile(im.get("source_path", ""))
        ]
        self.reordenar_pela_hierarquia()
        self.linhas_extras = [
            ExtraTableRow.from_dict(x) for x in dados.get("linhas_extras", [])
        ]
        self.arquivo_sessao_atual = dados.get("arquivo_sessao_atual")
        self.modificado = True

    @classmethod
    def limpar_autosave(cls) -> None:
        arq = cls.caminho_autosave()
        if arq.is_file():
            try:
                arq.unlink()
            except OSError:
                pass


def _estilizar_aba_excel(ws) -> None:
    """Formata cabeçalho LATOX (#006370), bordas suaves, congelamento e largura automática."""
    fill_header = PatternFill(start_color="006370", end_color="006370", fill_type="solid")
    font_header = Font(color="FFFFFF", bold=True, name="Segoe UI", size=10)
    font_corpo = Font(color="1E293B", name="Segoe UI", size=10)
    alinhamento_header = Alignment(horizontal="center", vertical="center", wrap_text=True)
    borda_fina = Border(
        left=Side(style="thin", color="E2E8F0"),
        right=Side(style="thin", color="E2E8F0"),
        top=Side(style="thin", color="E2E8F0"),
        bottom=Side(style="thin", color="E2E8F0"),
    )

    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 26

    for cell in ws[1]:
        cell.fill = fill_header
        cell.font = font_header
        cell.alignment = alinhamento_header
        cell.border = borda_fina

    formatos_numericos = {
        "Tempo (h)": "0.##",
        "Área da Ferida (µm²)": "#,##0.00",
        "Área da Ferida (mm²)": "0.0000",
        "Fechamento (%)": "0.00",
        "Média Área (µm²)": "#,##0.00",
        "DP Área (µm²)": "#,##0.00",
        "Média Fechamento (%)": "0.00",
        "DP Fechamento (%)": "0.00",
        "EPM Fechamento (%)": "0.00",
    }

    cabecalhos = {cell.column: str(cell.value or "") for cell in ws[1]}

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=ws.max_column):
        for cell in row:
            cell.font = font_corpo
            cell.border = borda_fina
            nome_col = cabecalhos.get(cell.column, "")
            if nome_col in formatos_numericos and isinstance(cell.value, (int, float)):
                cell.number_format = formatos_numericos[nome_col]

    for col_idx in range(1, ws.max_column + 1):
        letra = get_column_letter(col_idx)
        max_len = max(
            (len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(1, ws.max_row + 1)),
            default=12,
        )
        ws.column_dimensions[letra].width = min(max(max_len + 4, 15), 45)
