"""
LATOX WoundHeal Desktop — Interface Nativa Windows 11 (100% Python / PySide6).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Callable, List, Optional, Tuple

import numpy as np
import pandas as pd
from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QModelIndex,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QThread,
    QTimer,
    QUrl,
    Property,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QDesktopServices,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QFontMetrics,
    QIcon,
    QImage,
    QKeyEvent,
    QKeySequence,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QShortcut,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from woundheal_core import (
    APP_VERSION,
    VERSAO_TUTORIAL_ATUAL,
    AssaySession,
    ExtraTableRow,
    ImageRecord,
    PhotoFolder,
    carregar_preferencias_usuario,
    processar_imagem_ferida,
    resource_path,
    salvar_preferencias_usuario,
    verificar_atualizacao_github,
)

EXTENSOES_IMAGEM = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}


def aplicar_sombra_card(widget: QWidget, blur: int = 22, dy: int = 3, alpha: int = 18) -> None:
    """Aplica sombra suave estilo card Windows 11."""
    efeito = QGraphicsDropShadowEffect(widget)
    efeito.setBlurRadius(blur)
    efeito.setOffset(0, dy)
    efeito.setColor(QColor(15, 23, 42, alpha))
    widget.setGraphicsEffect(efeito)


def numpy_rgb_para_qpixmap(arr_rgb: np.ndarray) -> QPixmap:
    """Converte array RGB uint8 contíguo em QPixmap de alta nitidez."""
    arr_c = np.ascontiguousarray(arr_rgb, dtype=np.uint8)
    h, w, ch = arr_c.shape
    bytes_por_linha = ch * w
    qimg = QImage(arr_c.data, w, h, bytes_por_linha, QImage.Format.Format_RGB888).copy()
    return QPixmap.fromImage(qimg)


class MinimalIcons:
    """
    Gerador 100% Python de ícones vetoriais minimalistas em linha fina (estilo Fluent / Lucide),
    renderizados em alta densidade (2x HiDPI) sem depender de emojis do sistema.
    """

    @staticmethod
    def _canvas(size: int = 16) -> Tuple[QPixmap, QPainter]:
        escala = 2
        pm = QPixmap(size * escala, size * escala)
        pm.fill(Qt.GlobalColor.transparent)
        pm.setDevicePixelRatio(escala)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        return pm, p

    @staticmethod
    def _pen(color: str, width: float = 1.5) -> QPen:
        pen = QPen(QColor(color), width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        return pen

    @classmethod
    def search(cls, color: str = "#64748B") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(7.0, 7.0), 4.2, 4.2)
        p.drawLine(QPointF(10.1, 10.1), QPointF(13.6, 13.6))
        p.end()
        return QIcon(pm)

    @classmethod
    def sliders(cls, color: str = "#00525E", bg_dot: str = "#FFFFFF") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.4))
        p.drawLine(QPointF(2.5, 4.2), QPointF(13.5, 4.2))
        p.drawLine(QPointF(2.5, 8.0), QPointF(13.5, 8.0))
        p.drawLine(QPointF(2.5, 11.8), QPointF(13.5, 11.8))
        p.setBrush(QBrush(QColor(bg_dot)))
        p.drawEllipse(QPointF(6.0, 4.2), 1.6, 1.6)
        p.drawEllipse(QPointF(10.5, 8.0), 1.6, 1.6)
        p.drawEllipse(QPointF(5.2, 11.8), 1.6, 1.6)
        p.end()
        return QIcon(pm)

    @classmethod
    def table(cls, color: str = "#334155") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(2.2, 2.8, 11.6, 10.4), 2.0, 2.0)
        p.drawLine(QPointF(2.4, 6.3), QPointF(13.6, 6.3))
        p.drawLine(QPointF(2.4, 9.7), QPointF(13.6, 9.7))
        p.drawLine(QPointF(6.8, 6.3), QPointF(6.8, 13.0))
        p.end()
        return QIcon(pm)

    @classmethod
    def polygon(cls, color: str = "#334155") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.4))
        pts = [QPointF(4.0, 3.5), QPointF(12.4, 4.6), QPointF(11.0, 12.4), QPointF(3.2, 11.2)]
        for i in range(len(pts)):
            p.drawLine(pts[i], pts[(i + 1) % len(pts)])
        p.setBrush(QBrush(QColor(color)))
        for pt in pts:
            p.drawEllipse(pt, 1.3, 1.3)
        p.end()
        return QIcon(pm)

    @classmethod
    def folder(cls, color: str = "#1E293B", plus_sign: bool = False) -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(2.2, 4.8)
        path.lineTo(2.2, 12.2)
        path.quadTo(2.2, 13.0, 3.0, 13.0)
        path.lineTo(13.0, 13.0)
        path.quadTo(13.8, 13.0, 13.8, 12.2)
        path.lineTo(13.8, 6.0)
        path.quadTo(13.8, 5.2, 13.0, 5.2)
        path.lineTo(7.8, 5.2)
        path.lineTo(6.4, 3.6)
        path.lineTo(3.0, 3.6)
        path.quadTo(2.2, 3.6, 2.2, 4.8)
        p.drawPath(path)
        if plus_sign:
            p.drawLine(QPointF(8.0, 7.3), QPointF(8.0, 10.9))
            p.drawLine(QPointF(6.2, 9.1), QPointF(9.8, 9.1))
        p.end()
        return QIcon(pm)

    @classmethod
    def ungroup(cls, color: str = "#1E293B") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(2.3, 2.5, 6.5, 6.5), 1.5, 1.5)
        p.drawRoundedRect(QRectF(7.2, 7.0, 6.5, 6.5), 1.5, 1.5)
        p.end()
        return QIcon(pm)

    @classmethod
    def check_circle(cls, color: str = "#059669", filled: bool = False) -> QIcon:
        pm, p = cls._canvas(16)
        if filled:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(QColor(color)))
            p.drawEllipse(QPointF(8.0, 8.0), 6.2, 6.2)
            p.setPen(cls._pen("#FFFFFF", 1.7))
        else:
            p.setPen(cls._pen(color, 1.4))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(8.0, 8.0), 5.8, 5.8)
        p.drawLine(QPointF(5.3, 8.2), QPointF(7.2, 10.1))
        p.drawLine(QPointF(7.2, 10.1), QPointF(10.9, 6.1))
        p.end()
        return QIcon(pm)

    @classmethod
    def download(cls, color: str = "#FFFFFF") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.6))
        p.drawLine(QPointF(8.0, 2.8), QPointF(8.0, 10.2))
        p.drawLine(QPointF(5.2, 7.6), QPointF(8.0, 10.5))
        p.drawLine(QPointF(10.8, 7.6), QPointF(8.0, 10.5))
        p.drawLine(QPointF(3.0, 12.8), QPointF(13.0, 12.8))
        p.end()
        return QIcon(pm)

    @classmethod
    def plus(cls, color: str = "#1E293B") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.6))
        p.drawLine(QPointF(8.0, 3.5), QPointF(8.0, 12.5))
        p.drawLine(QPointF(3.5, 8.0), QPointF(12.5, 8.0))
        p.end()
        return QIcon(pm)

    @classmethod
    def trash(cls, color: str = "#B91C1C") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawLine(QPointF(3.2, 4.6), QPointF(12.8, 4.6))
        p.drawLine(QPointF(6.2, 3.0), QPointF(9.8, 3.0))
        p.drawRoundedRect(QRectF(4.6, 4.6, 6.8, 8.4), 1.3, 1.3)
        p.drawLine(QPointF(6.8, 7.0), QPointF(6.8, 10.8))
        p.drawLine(QPointF(9.2, 7.0), QPointF(9.2, 10.8))
        p.end()
        return QIcon(pm)

    @classmethod
    def edit(cls, color: str = "#334155") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(3.2, 12.8)
        path.lineTo(4.0, 9.6)
        path.lineTo(10.6, 3.0)
        path.lineTo(13.0, 5.4)
        path.lineTo(6.4, 12.0)
        path.closeSubpath()
        p.drawPath(path)
        p.end()
        return QIcon(pm)

    @classmethod
    def tag(cls, color: str = "#334155") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(2.8, 3.0)
        path.lineTo(8.2, 3.0)
        path.lineTo(13.2, 8.0)
        path.lineTo(8.0, 13.2)
        path.lineTo(2.8, 8.0)
        path.closeSubpath()
        p.drawPath(path)
        p.drawEllipse(QPointF(5.6, 5.6), 0.9, 0.9)
        p.end()
        return QIcon(pm)

    @classmethod
    def undo(cls, color: str = "#334155") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(3.2, 6.2)
        path.lineTo(9.8, 6.2)
        path.quadTo(13.2, 6.2, 13.2, 9.4)
        path.quadTo(13.2, 12.6, 9.8, 12.6)
        path.lineTo(5.8, 12.6)
        p.drawPath(path)
        p.drawLine(QPointF(5.8, 3.6), QPointF(3.0, 6.2))
        p.drawLine(QPointF(5.8, 8.8), QPointF(3.0, 6.2))
        p.end()
        return QIcon(pm)

    @classmethod
    def redo(cls, color: str = "#334155") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(12.8, 6.2)
        path.lineTo(6.2, 6.2)
        path.quadTo(2.8, 6.2, 2.8, 9.4)
        path.quadTo(2.8, 12.6, 6.2, 12.6)
        path.lineTo(10.2, 12.6)
        p.drawPath(path)
        p.drawLine(QPointF(10.2, 3.6), QPointF(13.0, 6.2))
        p.drawLine(QPointF(10.2, 8.8), QPointF(13.0, 6.2))
        p.end()
        return QIcon(pm)

    @classmethod
    def moon(cls, color: str = "#475569") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.45))
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(12.6, 9.4)
        path.arcTo(QRectF(2.8, 2.8, 10.4, 10.4), -18.0, -252.0)
        path.arcTo(QRectF(6.0, 1.8, 8.6, 8.6), 132.0, 114.0)
        path.closeSubpath()
        p.drawPath(path)
        p.end()
        return QIcon(pm)

    @classmethod
    def sun(cls, color: str = "#FBBF24") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(8.0, 8.0), 2.8, 2.8)
        raios = [
            (8.0, 2.2, 8.0, 3.5),
            (8.0, 12.5, 8.0, 13.8),
            (2.2, 8.0, 3.5, 8.0),
            (12.5, 8.0, 13.8, 8.0),
            (3.9, 3.9, 4.9, 4.9),
            (11.1, 11.1, 12.1, 12.1),
            (12.1, 3.9, 11.1, 4.9),
            (4.9, 11.1, 3.9, 12.1),
        ]
        for x1, y1, x2, y2 in raios:
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        p.end()
        return QIcon(pm)

    @classmethod
    def help_circle(cls, color: str = "#475569") -> QIcon:
        pm, p = cls._canvas(16)
        p.setPen(cls._pen(color, 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(8.0, 8.0), 5.8, 5.8)
        path = QPainterPath()
        path.moveTo(6.3, 6.4)
        path.cubicTo(6.3, 4.7, 9.8, 4.7, 9.8, 6.5)
        path.cubicTo(9.8, 7.7, 8.0, 7.9, 8.0, 9.2)
        p.drawPath(path)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(color)))
        p.drawEllipse(QPointF(8.0, 11.3), 0.85, 0.85)
        p.end()
        return QIcon(pm)


class Win11ToggleSwitch(QAbstractButton):
    """Interruptor deslizante (Toggle Switch) inspirado no Windows 11 Fluent Design."""

    def __init__(self, texto: str = "", checked: bool = True, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setText(texto)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._tema_escuro: bool = False
        self._pos_thumb: float = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"thumbPos", self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._iniciar_animacao)

    def definir_tema(self, escuro: bool) -> None:
        self._tema_escuro = bool(escuro)
        self.update()

    def get_thumb_pos(self) -> float:
        return self._pos_thumb

    def set_thumb_pos(self, val: float) -> None:
        self._pos_thumb = val
        self.update()

    thumbPos = Property(float, get_thumb_pos, set_thumb_pos)

    def _iniciar_animacao(self, ligado: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._pos_thumb)
        self._anim.setEndValue(1.0 if ligado else 0.0)
        self._anim.start()

    def sizeHint(self) -> QSize:
        fm = self.fontMetrics()
        largura_txt = fm.horizontalAdvance(self.text()) + 10 if self.text() else 0
        return QSize(42 + largura_txt, 24)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        track_w, track_h = 40.0, 20.0
        y0 = (self.height() - track_h) / 2.0
        rect_track = QRectF(1.0, y0, track_w, track_h)

        if self.isChecked():
            if self.isEnabled():
                cor_fundo = QColor("#0D9488" if self._tema_escuro else "#006370")
            else:
                cor_fundo = QColor("#475569" if self._tema_escuro else "#94A3B8")
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(cor_fundo))
        else:
            if self._tema_escuro:
                p.setPen(QPen(QColor("#64748B"), 1.4))
                p.setBrush(QBrush(QColor("#1E293B")))
            else:
                p.setPen(QPen(QColor("#94A3B8"), 1.4))
                p.setBrush(QBrush(QColor("#F1F5F9")))

        p.drawRoundedRect(rect_track, track_h / 2.0, track_h / 2.0)

        margem = 3.0
        diam = track_h - 2 * margem
        x_thumb = 1.0 + margem + self._pos_thumb * (track_w - 2 * margem - diam)
        if self.isChecked():
            cor_thumb = QColor("#FFFFFF")
        else:
            cor_thumb = QColor("#CBD5E1" if self._tema_escuro else "#64748B")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(cor_thumb))
        p.drawEllipse(QRectF(x_thumb, y0 + margem, diam, diam))

        if self.text():
            if self.isEnabled():
                cor_txt = QColor("#E2E8F0" if self._tema_escuro else "#1E293B")
            else:
                cor_txt = QColor("#64748B" if self._tema_escuro else "#94A3B8")
            p.setPen(cor_txt)
            p.setFont(self.font())
            rect_txt = QRectF(track_w + 10.0, 0, self.width() - track_w - 10.0, self.height())
            p.drawText(rect_txt, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        p.end()


class InteractiveImageCanvas(QGraphicsView):
    """
    Visualizador de imagem de alta performance com:
    - Zoom suave na roda do mouse e Pan (arraste com botão direito ou do meio)
    - Clique de vértices normalizados [0..1] para Desenho Manual de Polígono
    - Linha elástica ao vivo durante o desenho manual
    """

    pontoAdicionado = Signal(float, float)
    fecharPoligonoSolicitado = Signal()
    desfazerPontoSolicitado = Signal()

    def __init__(self, interativo_poligono: bool = False, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self._pixmap_item = QGraphicsPixmapItem()
        self._pixmap_item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self._scene.addItem(self._pixmap_item)

        self.interativo_poligono = interativo_poligono
        self.modo_desenho_ativo = False
        self._pontos_em_aberto: List[Tuple[float, float]] = []
        self._cursor_norm: Optional[Tuple[float, float]] = None
        self._zoom_manual = False
        self._panning = False
        self._pan_inicio = QPointF()

        self.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setBackgroundBrush(QBrush(QColor("#0F172A")))
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMouseTracking(True)

    def definir_pixmap(self, pixmap: QPixmap, preservar_zoom: bool = True) -> None:
        mudou_tamanho = self._pixmap_item.pixmap().size() != pixmap.size()
        self._pixmap_item.setPixmap(pixmap)
        self._scene.setSceneRect(QRectF(pixmap.rect()))
        if not preservar_zoom or not self._zoom_manual or mudou_tamanho:
            self.ajustar_a_tela()
        self.viewport().update()

    def limpar(self) -> None:
        self._pixmap_item.setPixmap(QPixmap())
        self._pontos_em_aberto = []
        self._cursor_norm = None
        self._zoom_manual = False
        self.viewport().update()

    def atualizar_estado_poligono(
        self, ativo: bool, pontos_abertos: List[Tuple[float, float]]
    ) -> None:
        self.modo_desenho_ativo = ativo and self.interativo_poligono
        self._pontos_em_aberto = list(pontos_abertos)
        self.setCursor(
            Qt.CursorShape.CrossCursor if self.modo_desenho_ativo else Qt.CursorShape.ArrowCursor
        )
        self.viewport().update()

    def ajustar_a_tela(self) -> None:
        pm = self._pixmap_item.pixmap()
        if pm.isNull():
            return
        self._zoom_manual = False
        self.resetTransform()
        self.fitInView(self._pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if not self._zoom_manual and not self._pixmap_item.pixmap().isNull():
            self.fitInView(self._pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)

    def wheelEvent(self, event: QWheelEvent) -> None:
        if self._pixmap_item.pixmap().isNull():
            return
        self._zoom_manual = True
        fator = 1.18 if event.angleDelta().y() > 0 else (1.0 / 1.18)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.scale(fator, fator)

    def _converter_para_norm(self, pos_view) -> Optional[Tuple[float, float]]:
        pm = self._pixmap_item.pixmap()
        if pm.isNull() or pm.width() <= 0 or pm.height() <= 0:
            return None
        pt_cena = self.mapToScene(pos_view)
        xn = min(max(pt_cena.x() / pm.width(), 0.0), 1.0)
        yn = min(max(pt_cena.y() / pm.height(), 0.0), 1.0)
        return (xn, yn)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() in (Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton):
            if self.modo_desenho_ativo and event.button() == Qt.MouseButton.RightButton and self._pontos_em_aberto:
                self.desfazerPontoSolicitado.emit()
                event.accept()
                return
            self._panning = True
            self._pan_inicio = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return

        if self.modo_desenho_ativo and event.button() == Qt.MouseButton.LeftButton:
            coord = self._converter_para_norm(event.position().toPoint())
            if coord is not None:
                # Se clicou próximo ao ponto inicial e já há >= 3 pontos, fecha o polígono
                if len(self._pontos_em_aberto) >= 3:
                    pm = self._pixmap_item.pixmap()
                    p0_scene = QPointF(
                        self._pontos_em_aberto[0][0] * pm.width(),
                        self._pontos_em_aberto[0][1] * pm.height(),
                    )
                    p0_view = self.mapFromScene(p0_scene)
                    dist_px = (QPointF(p0_view) - event.position()).manhattanLength()
                    if dist_px <= 16:
                        self.fecharPoligonoSolicitado.emit()
                        event.accept()
                        return
                self.pontoAdicionado.emit(coord[0], coord[1])
                event.accept()
                return

        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if self.modo_desenho_ativo and event.button() == Qt.MouseButton.LeftButton:
            if len(self._pontos_em_aberto) >= 3:
                self.fecharPoligonoSolicitado.emit()
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._panning:
            delta = event.position() - self._pan_inicio
            self._pan_inicio = event.position()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - int(delta.x())
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - int(delta.y())
            )
            event.accept()
            return

        if self.modo_desenho_ativo:
            self._cursor_norm = self._converter_para_norm(event.position().toPoint())
            if self._pontos_em_aberto:
                self.viewport().update()

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._panning:
            self._panning = False
            self.setCursor(
                Qt.CursorShape.CrossCursor if self.modo_desenho_ativo else Qt.CursorShape.ArrowCursor
            )
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def drawForeground(self, painter: QPainter, _rect: QRectF) -> None:
        """Desenha linha-guia elástica entre o último ponto clicado e o cursor do mouse."""
        if (
            self.modo_desenho_ativo
            and self._pontos_em_aberto
            and self._cursor_norm is not None
            and not self._pixmap_item.pixmap().isNull()
        ):
            pm = self._pixmap_item.pixmap()
            ult = self._pontos_em_aberto[-1]
            p_ini = QPointF(ult[0] * pm.width(), ult[1] * pm.height())
            p_fim = QPointF(self._cursor_norm[0] * pm.width(), self._cursor_norm[1] * pm.height())
            pen = QPen(QColor(250, 204, 21, 220), 2.0, Qt.PenStyle.DashLine)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.drawLine(p_ini, p_fim)


class SpreadsheetTableWidget(QTableWidget):
    """Tabela estilo Excel/GraphPad Prism com suporte a Ctrl+C e Ctrl+V em múltiplas células."""

    celulasColadas = Signal()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.matches(QKeySequence.StandardKey.Copy):
            self._copiar_selecao()
            return
        if event.matches(QKeySequence.StandardKey.Paste):
            self._colar_area_transferencia()
            return
        super().keyPressEvent(event)

    def _copiar_selecao(self) -> None:
        ranges = self.selectedRanges()
        if not ranges:
            return
        r = ranges[0]
        linhas_txt = []
        for row in range(r.topRow(), r.bottomRow() + 1):
            cols_txt = []
            for col in range(r.leftColumn(), r.rightColumn() + 1):
                item = self.item(row, col)
                cols_txt.append(item.text() if item else "")
            linhas_txt.append("\t".join(cols_txt))
        QApplication.clipboard().setText("\n".join(linhas_txt))

    def _colar_area_transferencia(self) -> None:
        texto = QApplication.clipboard().text()
        if not texto:
            return
        linha_ini = max(0, self.currentRow())
        col_ini = max(0, self.currentColumn())
        linhas_clip = texto.splitlines()

        self.blockSignals(True)
        try:
            for dr, linha in enumerate(linhas_clip):
                r_alvo = linha_ini + dr
                if r_alvo >= self.rowCount():
                    break
                valores = linha.split("\t")
                for dc, val in enumerate(valores):
                    c_alvo = col_ini + dc
                    if c_alvo >= self.columnCount():
                        break
                    item = self.item(r_alvo, c_alvo)
                    if item and (item.flags() & Qt.ItemFlag.ItemIsEditable):
                        item.setText(val.strip())
        finally:
            self.blockSignals(False)

        self.celulasColadas.emit()


class TableCheckDelegate(QStyledItemDelegate):
    """Renderiza o checkbox da coluna OK da tabela com alto contraste no Modo Claro e Escuro."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._tema_escuro: bool = False

    def definir_tema(self, escuro: bool) -> None:
        self._tema_escuro = bool(escuro)

    def paint(
        self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex
    ) -> None:
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        estilo = opt.widget.style() if opt.widget else QApplication.style()

        # Desenha o fundo da célula (normal/alternado/selecionado) sem o checkbox nativo
        opt_sem_chk = QStyleOptionViewItem(opt)
        opt_sem_chk.features &= ~QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
        opt_sem_chk.text = ""
        estilo.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt_sem_chk, painter, opt.widget)

        r_ind = estilo.subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator, opt, opt.widget)
        cx, cy = r_ind.center().x(), r_ind.center().y()
        r_box = QRectF(cx - 8.0, cy - 8.0, 16.0, 16.0)
        marcado = opt.checkState == Qt.CheckState.Checked

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if marcado:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor("#10B981" if self._tema_escuro else "#059669")))
            painter.drawRoundedRect(r_box, 4.5, 4.5)
            pen_chk = QPen(QColor("#FFFFFF"), 1.8)
            pen_chk.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen_chk.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen_chk)
            painter.drawLine(QPointF(r_box.left() + 4.2, r_box.top() + 8.3), QPointF(r_box.left() + 6.9, r_box.top() + 11.0))
            painter.drawLine(QPointF(r_box.left() + 6.9, r_box.top() + 11.0), QPointF(r_box.left() + 11.8, r_box.top() + 5.3))
        else:
            if self._tema_escuro:
                painter.setPen(QPen(QColor("#64748B"), 1.5))
                painter.setBrush(QBrush(QColor("#0F172A")))
            else:
                painter.setPen(QPen(QColor("#94A3B8"), 1.4))
                painter.setBrush(QBrush(QColor("#FFFFFF")))
            painter.drawRoundedRect(r_box, 4.5, 4.5)
        painter.restore()


ROLE_TIPO_ARVORE = Qt.ItemDataRole.UserRole
ROLE_ID_ARVORE = Qt.ItemDataRole.UserRole + 1
ROLE_SUBTITULO_ARVORE = Qt.ItemDataRole.UserRole + 2
ROLE_NUM_ARVORE = Qt.ItemDataRole.UserRole + 3
ROLE_OK_ARVORE = Qt.ItemDataRole.UserRole + 4
ROLE_MODO_ARVORE = Qt.ItemDataRole.UserRole + 5
ROLE_PASTA_COMPLETA_ARVORE = Qt.ItemDataRole.UserRole + 6


class LayerTreeItemDelegate(QStyledItemDelegate):
    """
    Renderizador minimalista estilo painel de Camadas/Grupos do Photoshop + Windows 11:
    - Ícones vetoriais limpos em linha fina (zero emojis)
    - Checkbox interativo de validação ("Análise OK") à esquerda de cada foto
    - Edição por duplo-clique apenas do nome limpo do item
    - Suporte completo a Modo Claro e Modo Escuro
    """

    LARGURA_ZONA_CHECK = 30

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._tema_escuro: bool = False

    def definir_tema(self, escuro: bool) -> None:
        self._tema_escuro = bool(escuro)

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        tipo = index.data(ROLE_TIPO_ARVORE)
        altura = 34 if tipo == "pasta" else 48
        return QSize(option.rect.width(), altura)

    def createEditor(
        self, parent: QWidget, _option: QStyleOptionViewItem, _index: QModelIndex
    ) -> QWidget:
        editor = QLineEdit(parent)
        if self._tema_escuro:
            editor.setStyleSheet(
                "QLineEdit {"
                "  background-color: #0F172A;"
                "  border: 2px solid #2DD4BF;"
                "  border-radius: 6px;"
                "  padding: 2px 6px;"
                "  font-size: 12px;"
                "  font-weight: 600;"
                "  color: #F8FAFC;"
                "}"
            )
        else:
            editor.setStyleSheet(
                "QLineEdit {"
                "  background-color: #FFFFFF;"
                "  border: 2px solid #006370;"
                "  border-radius: 6px;"
                "  padding: 2px 6px;"
                "  font-size: 12px;"
                "  font-weight: 600;"
                "  color: #0F172A;"
                "}"
            )
        return editor

    def setEditorData(self, editor: QWidget, index: QModelIndex) -> None:
        if isinstance(editor, QLineEdit):
            texto = str(index.data(Qt.ItemDataRole.EditRole) or "")
            editor.setText(texto)
            tipo = index.data(ROLE_TIPO_ARVORE)
            if tipo == "imagem":
                raiz, ext = os.path.splitext(texto)
                if raiz and ext.lower() in EXTENSOES_IMAGEM:
                    QTimer.singleShot(0, lambda: editor.setSelection(0, len(raiz)))
                    return
            QTimer.singleShot(0, editor.selectAll)

    def setModelData(self, editor: QWidget, model, index: QModelIndex) -> None:
        if isinstance(editor, QLineEdit):
            novo = editor.text().strip()
            if novo:
                model.setData(index, novo, Qt.ItemDataRole.EditRole)

    def updateEditorGeometry(
        self, editor: QWidget, option: QStyleOptionViewItem, index: QModelIndex
    ) -> None:
        recuo_esq = self.LARGURA_ZONA_CHECK if index.data(ROLE_TIPO_ARVORE) == "imagem" else 28
        rect_ed = QRect(option.rect.adjusted(recuo_esq, 4, -6, -4))
        rect_ed.setHeight(min(28, option.rect.height() - 6))
        editor.setGeometry(rect_ed)

    def _desenhar_icone_pasta(self, p: QPainter, x: float, y: float, aberto: bool) -> None:
        p.save()
        cor_traco = QColor("#2DD4BF" if self._tema_escuro else "#006370")
        pen = QPen(cor_traco, 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        if self._tema_escuro:
            p.setBrush(QBrush(QColor("#115E59") if aberto else QColor("#134E4A")))
        else:
            p.setBrush(QBrush(QColor("#D8EFF2") if aberto else QColor("#E6F4F6")))

        path = QPainterPath()
        path.moveTo(x, y + 3.0)
        path.lineTo(x, y + 13.0)
        path.quadTo(x, y + 14.2, x + 1.2, y + 14.2)
        path.lineTo(x + 15.2, y + 14.2)
        path.quadTo(x + 16.4, y + 14.2, x + 16.4, y + 13.0)
        path.lineTo(x + 16.4, y + 5.0)
        path.quadTo(x + 16.4, y + 3.8, x + 15.2, y + 3.8)
        path.lineTo(x + 8.0, y + 3.8)
        path.lineTo(x + 6.2, y + 1.6)
        path.lineTo(x + 1.2, y + 1.6)
        path.quadTo(x, y + 1.6, x, y + 3.0)
        p.drawPath(path)
        p.restore()

    def _desenhar_checkbox_ok(self, p: QPainter, x: float, y: float, marcado: bool) -> None:
        p.save()
        r_box = QRectF(x, y, 16.0, 16.0)
        if marcado:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(QColor("#10B981" if self._tema_escuro else "#059669")))
            p.drawRoundedRect(r_box, 4.5, 4.5)
            pen_chk = QPen(QColor("#FFFFFF"), 1.8)
            pen_chk.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen_chk.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen_chk)
            p.drawLine(QPointF(x + 4.2, y + 8.3), QPointF(x + 6.9, y + 11.0))
            p.drawLine(QPointF(x + 6.9, y + 11.0), QPointF(x + 11.8, y + 5.3))
        else:
            if self._tema_escuro:
                p.setPen(QPen(QColor("#64748B"), 1.4))
                p.setBrush(QBrush(QColor("#0F172A")))
            else:
                p.setPen(QPen(QColor("#94A3B8"), 1.4))
                p.setBrush(QBrush(QColor("#FFFFFF")))
            p.drawRoundedRect(r_box, 4.5, 4.5)
        p.restore()

    def _desenhar_mini_icone_modo(self, p: QPainter, x: float, y: float, modo: str, cor: QColor) -> None:
        p.save()
        pen = QPen(cor, 1.2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        if modo == "manual":
            pts = [
                QPointF(x + 1.5, y + 1.5),
                QPointF(x + 9.0, y + 2.5),
                QPointF(x + 7.8, y + 9.0),
                QPointF(x + 1.0, y + 8.0),
            ]
            for i in range(4):
                p.drawLine(pts[i], pts[(i + 1) % 4])
        elif modo == "intensidade":
            p.drawEllipse(QPointF(x + 5.0, y + 5.0), 4.2, 4.2)
            p.drawLine(QPointF(x + 5.0, y + 1.0), QPointF(x + 5.0, y + 9.0))
        else:
            p.drawLine(QPointF(x + 1.0, y + 2.5), QPointF(x + 9.5, y + 2.5))
            p.drawLine(QPointF(x + 1.0, y + 5.5), QPointF(x + 9.5, y + 5.5))
            p.drawLine(QPointF(x + 1.0, y + 8.5), QPointF(x + 9.5, y + 8.5))
            p.setBrush(QBrush(cor))
            p.drawEllipse(QPointF(x + 3.5, y + 2.5), 1.1, 1.1)
            p.drawEllipse(QPointF(x + 7.0, y + 5.5), 1.1, 1.1)
            p.drawEllipse(QPointF(x + 4.2, y + 8.5), 1.1, 1.1)
        p.restore()

    def paint(
        self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex
    ) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        escuro = self._tema_escuro
        tipo = index.data(ROLE_TIPO_ARVORE)
        nome = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        subtitulo = str(index.data(ROLE_SUBTITULO_ARVORE) or "")
        selecionado = bool(option.state & QStyle.StateFlag.State_Selected)
        hover = bool(option.state & QStyle.StateFlag.State_MouseOver)
        aberto = bool(option.state & QStyle.StateFlag.State_Open)

        r_card = QRectF(option.rect.adjusted(2, 2, -4, -2))
        if selecionado:
            painter.setBrush(QBrush(QColor("#134E4A" if escuro else "#E0F2F4")))
            painter.setPen(QPen(QColor("#2DD4BF" if escuro else "#7CC4CE"), 1.2))
            painter.drawRoundedRect(r_card, 7.0, 7.0)
        elif hover:
            painter.setBrush(QBrush(QColor("#1E293B" if escuro else "#EFF6FF")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(r_card, 7.0, 7.0)
        elif tipo == "pasta":
            painter.setBrush(QBrush(QColor("#1E293B" if escuro else "#F1F5F9")))
            painter.setPen(QPen(QColor("#334155" if escuro else "#E2E8F0"), 1.0))
            painter.drawRoundedRect(r_card, 7.0, 7.0)

        if tipo == "pasta":
            x_icone = r_card.left() + 8
            y_icone = r_card.center().y() - 8
            self._desenhar_icone_pasta(painter, x_icone, y_icone, aberto)

            fonte_pasta = QFont("Segoe UI", 9)
            fonte_pasta.setBold(True)
            painter.setFont(fonte_pasta)
            fm_p = QFontMetrics(fonte_pasta)

            pasta_completa = bool(index.data(ROLE_PASTA_COMPLETA_ARVORE))
            largura_badge = 0
            if subtitulo:
                fonte_b = QFont("Segoe UI", 8)
                fonte_b.setWeight(QFont.Weight.DemiBold if pasta_completa else QFont.Weight.Normal)
                fm_b = QFontMetrics(fonte_b)
                largura_badge = fm_b.horizontalAdvance(subtitulo) + 14
                r_badge = QRectF(
                    r_card.right() - largura_badge - 6,
                    r_card.center().y() - 9,
                    largura_badge,
                    18,
                )
                if pasta_completa:
                    cor_bg_b = QColor("#064E3B" if escuro else "#D1FAE5")
                    cor_fg_b = QColor("#6EE7B7" if escuro else "#047857")
                else:
                    if escuro:
                        cor_bg_b = QColor("#334155" if not selecionado else "#115E59")
                        cor_fg_b = QColor("#E2E8F0")
                    else:
                        cor_bg_b = QColor("#E2E8F0" if not selecionado else "#C5E7EC")
                        cor_fg_b = QColor("#334155")
                painter.setBrush(QBrush(cor_bg_b))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(r_badge, 8.0, 8.0)
                painter.setFont(fonte_b)
                painter.setPen(cor_fg_b)
                painter.drawText(r_badge, Qt.AlignmentFlag.AlignCenter, subtitulo)

            painter.setFont(fonte_pasta)
            if escuro:
                cor_tit_p = QColor("#CCFBF1" if selecionado else "#F1F5F9")
            else:
                cor_tit_p = QColor("#004E59" if selecionado else "#0F172A")
            painter.setPen(cor_tit_p)
            larg_disp = max(40, int(r_card.width() - 34 - largura_badge - 10))
            nome_elid = fm_p.elidedText(nome, Qt.TextElideMode.ElideRight, larg_disp)
            r_txt = QRectF(x_icone + 22, r_card.top(), larg_disp, r_card.height())
            painter.drawText(
                r_txt, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, nome_elid
            )
        else:
            ok_marcado = bool(index.data(ROLE_OK_ARVORE))
            modo_str = str(index.data(ROLE_MODO_ARVORE) or "textura")

            # Checkbox minimalista à esquerda da foto
            x_chk = r_card.left() + 7.0
            y_chk = r_card.center().y() - 8.0
            self._desenhar_checkbox_ok(painter, x_chk, y_chk, ok_marcado)

            x_texto = r_card.left() + self.LARGURA_ZONA_CHECK + 2.0
            larg_txt = max(50, int(r_card.right() - x_texto - 8))

            num = index.data(ROLE_NUM_ARVORE)
            prefixo = f"{num}. " if num else ""
            fonte_nome = QFont("Segoe UI", 9)
            fonte_nome.setWeight(QFont.Weight.DemiBold if selecionado else QFont.Weight.Normal)
            fm_n = QFontMetrics(fonte_nome)

            titulo_elid = fm_n.elidedText(
                f"{prefixo}{nome}", Qt.TextElideMode.ElideMiddle, larg_txt
            )

            painter.setFont(fonte_nome)
            if escuro:
                cor_tit_i = QColor("#CCFBF1" if selecionado else "#F1F5F9")
            else:
                cor_tit_i = QColor("#004E59" if selecionado else "#0F172A")
            painter.setPen(cor_tit_i)
            r_linha1 = QRectF(x_texto, r_card.top() + 4, larg_txt, 19)
            painter.drawText(
                r_linha1, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, titulo_elid
            )

            if subtitulo:
                if escuro:
                    cor_sub = QColor("#5EEAD4" if selecionado else "#94A3B8")
                else:
                    cor_sub = QColor("#006370" if selecionado else "#64748B")
                self._desenhar_mini_icone_modo(painter, x_texto, r_card.top() + 26, modo_str, cor_sub)

                fonte_sub = QFont("Segoe UI", 8)
                fm_s = QFontMetrics(fonte_sub)
                larg_sub = max(36, larg_txt - 14)
                sub_elid = fm_s.elidedText(subtitulo, Qt.TextElideMode.ElideRight, larg_sub)
                painter.setFont(fonte_sub)
                painter.setPen(cor_sub)
                r_linha2 = QRectF(x_texto + 14, r_card.top() + 23, larg_sub, 17)
                painter.drawText(
                    r_linha2, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, sub_elid
                )

        painter.restore()


class PhotoshopLayerTree(QTreeWidget):
    """
    Árvore de camadas e pastas inspirada no Adobe Photoshop:
    - Clique simples no checkbox esquerdo alterna o status "Análise OK"
    - Seleção múltipla (Ctrl+Clique / Shift+Clique) para agrupar (Ctrl+G)
    - Arrastar e soltar (Drag & Drop) fotos para dentro/fora de grupos e reordenar
    - Duplo-clique (ou F2) para renomear fotos e grupos diretamente
    """

    ordemHierarquiaAlterada = Signal()
    arquivosExternosSoltos = Signal(list, object)
    checklistFotoAlternado = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setHeaderHidden(True)
        self.setColumnCount(1)
        self.setIndentation(16)
        self.setAnimated(True)
        self.setExpandsOnDoubleClick(False)
        self.setUniformRowHeights(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
        )
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._delegate = LayerTreeItemDelegate(self)
        self.setItemDelegate(self._delegate)

    def definir_tema(self, escuro: bool) -> None:
        self._delegate.definir_tema(escuro)
        self.viewport().update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            pos_pt = event.position().toPoint()
            item = self.itemAt(pos_pt)
            if item is not None and item.data(0, ROLE_TIPO_ARVORE) == "imagem":
                rect_vis = self.visualItemRect(item)
                if rect_vis.left() <= pos_pt.x() <= rect_vis.left() + LayerTreeItemDelegate.LARGURA_ZONA_CHECK:
                    self.checklistFotoAlternado.emit(str(item.data(0, ROLE_ID_ARVORE)))
                    event.accept()
                    return
        super().mousePressEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            return
        super().dragMoveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        if event.mimeData().hasUrls():
            alvo = self.itemAt(event.position().toPoint())
            pasta_destino_id: Optional[str] = None
            if alvo is not None:
                if alvo.data(0, ROLE_TIPO_ARVORE) == "pasta":
                    pasta_destino_id = str(alvo.data(0, ROLE_ID_ARVORE))
                elif alvo.parent() is not None and alvo.parent().data(0, ROLE_TIPO_ARVORE) == "pasta":
                    pasta_destino_id = str(alvo.parent().data(0, ROLE_ID_ARVORE))

            caminhos: List[str] = []
            for url in event.mimeData().urls():
                p = url.toLocalFile()
                if not p:
                    continue
                if os.path.isfile(p) and os.path.splitext(p)[1].lower() in EXTENSOES_IMAGEM:
                    caminhos.append(p)
                elif os.path.isdir(p):
                    for raiz, _, arqs in os.walk(p):
                        for arq in sorted(arqs):
                            if os.path.splitext(arq)[1].lower() in EXTENSOES_IMAGEM:
                                caminhos.append(os.path.join(raiz, arq))
            if caminhos:
                self.arquivosExternosSoltos.emit(caminhos, pasta_destino_id)
                event.acceptProposedAction()
                return

        super().dropEvent(event)
        QTimer.singleShot(0, self.ordemHierarquiaAlterada.emit)


class TutorialCoachOverlay(QWidget):
    """
    Pop-up interativo de tutorial (coach-marks) estilo Windows 11 para 1º acesso.
    Destaca o botão/área correspondente com recorte luminoso e exibe um pequeno card
    explicativo passo a passo (compatível com Modo Claro e Modo Escuro).
    """

    concluido = Signal()

    def __init__(
        self,
        parent: QWidget,
        passos: List[Tuple[QWidget, str, str, Optional[Callable[[], None]]]],
        tema_escuro: bool = False,
        primeiro_uso: bool = True,
    ) -> None:
        super().__init__(parent)
        self._passos = passos
        self._indice = 0
        self._tema_escuro = bool(tema_escuro)
        self._primeiro_uso = bool(primeiro_uso)
        self._rect_alvo = QRect()

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setGeometry(parent.rect())

        # Card flutuante do pop-up
        self.card = QFrame(self)
        self.card.setObjectName("TutorialPopupCard")
        self.card.setFixedWidth(356)
        aplicar_sombra_card(self.card, blur=30, dy=6, alpha=70)

        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        # Topo: Badge de passo + legenda + botão Pular
        linha_topo = QHBoxLayout()
        linha_topo.setSpacing(8)

        self.lbl_passo = QLabel("Passo 1 de 5")
        self.lbl_passo.setObjectName("TutorialStepBadge")
        linha_topo.addWidget(self.lbl_passo)

        self.lbl_contexto = QLabel("Primeiro acesso" if primeiro_uso else "Guia rápido")
        self.lbl_contexto.setObjectName("TutorialMuted")
        linha_topo.addWidget(self.lbl_contexto)
        linha_topo.addStretch(1)

        self.btn_pular = QPushButton("Pular")
        self.btn_pular.setObjectName("TutorialGhostBtn")
        self.btn_pular.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pular.clicked.connect(self.encerrar)
        linha_topo.addWidget(self.btn_pular)
        lay.addLayout(linha_topo)

        # Título e texto explicativo
        self.lbl_titulo = QLabel("")
        self.lbl_titulo.setObjectName("TutorialTitle")
        self.lbl_titulo.setWordWrap(True)
        lay.addWidget(self.lbl_titulo)

        self.lbl_descricao = QLabel("")
        self.lbl_descricao.setObjectName("TutorialBody")
        self.lbl_descricao.setWordWrap(True)
        lay.addWidget(self.lbl_descricao)

        # Rodapé: indicadores de progresso + Anterior / Próximo
        linha_rodape = QHBoxLayout()
        linha_rodape.setSpacing(6)

        self._dots: List[QFrame] = []
        for _ in range(len(self._passos)):
            dot = QFrame()
            dot.setFixedSize(8, 8)
            dot.setObjectName("TutorialDot")
            self._dots.append(dot)
            linha_rodape.addWidget(dot)

        linha_rodape.addStretch(1)

        self.btn_anterior = QPushButton("Anterior")
        self.btn_anterior.setObjectName("TutorialSecBtn")
        self.btn_anterior.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_anterior.clicked.connect(self._passo_anterior)
        linha_rodape.addWidget(self.btn_anterior)

        self.btn_proximo = QPushButton("Próximo")
        self.btn_proximo.setObjectName("TutorialPriBtn")
        self.btn_proximo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_proximo.clicked.connect(self._passo_proximo)
        linha_rodape.addWidget(self.btn_proximo)

        lay.addLayout(linha_rodape)

        self.definir_tema(self._tema_escuro)
        self._mostrar_passo(0)

    def definir_tema(self, escuro: bool) -> None:
        self._tema_escuro = bool(escuro)
        if escuro:
            self.card.setStyleSheet(
                """
                QFrame#TutorialPopupCard {
                    background-color: #1E293B;
                    border: 1.5px solid #2DD4BF;
                    border-radius: 14px;
                }
                QLabel#TutorialStepBadge {
                    background-color: #134E4A;
                    color: #99F6E4;
                    border: 1px solid #0F766E;
                    border-radius: 8px;
                    padding: 2px 9px;
                    font-size: 11px;
                    font-weight: 700;
                }
                QLabel#TutorialMuted {
                    color: #94A3B8;
                    font-size: 11px;
                    font-weight: 600;
                }
                QLabel#TutorialTitle {
                    color: #F8FAFC;
                    font-size: 14px;
                    font-weight: 700;
                }
                QLabel#TutorialBody {
                    color: #CBD5E1;
                    font-size: 12.5px;
                    line-height: 1.35;
                }
                QPushButton#TutorialGhostBtn {
                    background-color: transparent;
                    border: none;
                    color: #94A3B8;
                    font-size: 12px;
                    font-weight: 600;
                    padding: 3px 6px;
                }
                QPushButton#TutorialGhostBtn:hover {
                    color: #F8FAFC;
                }
                QPushButton#TutorialSecBtn {
                    background-color: #273449;
                    border: 1px solid #3E4F69;
                    border-radius: 8px;
                    color: #E2E8F0;
                    font-size: 12px;
                    font-weight: 600;
                    padding: 6px 12px;
                }
                QPushButton#TutorialSecBtn:hover {
                    background-color: #334155;
                }
                QPushButton#TutorialPriBtn {
                    background-color: #0D9488;
                    border: 1px solid #14B8A6;
                    border-radius: 8px;
                    color: #FFFFFF;
                    font-size: 12px;
                    font-weight: 700;
                    padding: 6px 14px;
                }
                QPushButton#TutorialPriBtn:hover {
                    background-color: #14B8A6;
                }
                """
            )
        else:
            self.card.setStyleSheet(
                """
                QFrame#TutorialPopupCard {
                    background-color: #FFFFFF;
                    border: 1.5px solid #006370;
                    border-radius: 14px;
                }
                QLabel#TutorialStepBadge {
                    background-color: #E6F4F6;
                    color: #00525E;
                    border: 1px solid #B5DCE1;
                    border-radius: 8px;
                    padding: 2px 9px;
                    font-size: 11px;
                    font-weight: 700;
                }
                QLabel#TutorialMuted {
                    color: #64748B;
                    font-size: 11px;
                    font-weight: 600;
                }
                QLabel#TutorialTitle {
                    color: #0F172A;
                    font-size: 14px;
                    font-weight: 700;
                }
                QLabel#TutorialBody {
                    color: #334155;
                    font-size: 12.5px;
                    line-height: 1.35;
                }
                QPushButton#TutorialGhostBtn {
                    background-color: transparent;
                    border: none;
                    color: #64748B;
                    font-size: 12px;
                    font-weight: 600;
                    padding: 3px 6px;
                }
                QPushButton#TutorialGhostBtn:hover {
                    color: #0F172A;
                }
                QPushButton#TutorialSecBtn {
                    background-color: #F8FAFC;
                    border: 1px solid #CBD5E1;
                    border-radius: 8px;
                    color: #1E293B;
                    font-size: 12px;
                    font-weight: 600;
                    padding: 6px 12px;
                }
                QPushButton#TutorialSecBtn:hover {
                    background-color: #F1F5F9;
                }
                QPushButton#TutorialPriBtn {
                    background-color: #006370;
                    border: 1px solid #00525E;
                    border-radius: 8px;
                    color: #FFFFFF;
                    font-size: 12px;
                    font-weight: 700;
                    padding: 6px 14px;
                }
                QPushButton#TutorialPriBtn:hover {
                    background-color: #007786;
                }
                """
            )
        self._atualizar_dots()
        self.update()

    def _atualizar_dots(self) -> None:
        cor_ativo = "#2DD4BF" if self._tema_escuro else "#006370"
        cor_inativo = "#475569" if self._tema_escuro else "#CBD5E1"
        for i, dot in enumerate(self._dots):
            ativo = i == self._indice
            dot.setFixedSize(18 if ativo else 7, 7)
            dot.setStyleSheet(
                f"background-color: {cor_ativo if ativo else cor_inativo}; border-radius: 3px;"
            )

    def _calcular_rect_alvo(self, widget: Optional[QWidget]) -> QRect:
        if widget is None or not widget.isVisible():
            return QRect()
        topo_esq = widget.mapTo(self.parentWidget(), QPoint(0, 0))
        return QRect(topo_esq, widget.size())

    def _mostrar_passo(self, idx: int) -> None:
        if not self._passos:
            self.encerrar()
            return
        self._indice = max(0, min(idx, len(self._passos) - 1))
        alvo, titulo, descricao, antes_cb = self._passos[self._indice]

        if antes_cb is not None:
            antes_cb()
            QApplication.processEvents()

        total = len(self._passos)
        self.lbl_passo.setText(f"Passo {self._indice + 1} de {total}")
        self.lbl_titulo.setText(titulo)
        self.lbl_descricao.setText(descricao)
        self.btn_anterior.setVisible(self._indice > 0)
        self.btn_proximo.setText("Concluir" if self._indice == total - 1 else "Próximo")
        self._atualizar_dots()

        self._rect_alvo = self._calcular_rect_alvo(alvo)
        self.reposicionar()
        QTimer.singleShot(0, self.reposicionar)

    def reposicionar(self) -> None:
        pai = self.parentWidget()
        if pai is None:
            return
        self.setGeometry(pai.rect())
        if 0 <= self._indice < len(self._passos):
            self._rect_alvo = self._calcular_rect_alvo(self._passos[self._indice][0])

        self.card.adjustSize()
        cw = self.card.width()
        ch = self.card.sizeHint().height()
        self.card.resize(cw, ch)

        margem = 18
        espaco = 16
        w_tot = self.width()
        h_tot = self.height()

        if self._rect_alvo.isValid():
            r = self._rect_alvo
            # Prioriza espaço sem sobrepor o elemento destacado
            if r.right() + espaco + cw + margem <= w_tot and r.height() >= 70:
                x = r.right() + espaco
                y = r.top() + max(0, (r.height() - ch) // 3)
            elif r.bottom() + espaco + ch + margem <= h_tot:
                x = r.center().x() - cw // 2
                y = r.bottom() + espaco
            elif r.top() - espaco - ch >= margem:
                x = r.center().x() - cw // 2
                y = r.top() - espaco - ch
            elif r.right() + espaco + cw + margem <= w_tot:
                x = r.right() + espaco
                y = r.center().y() - ch // 2
            elif r.left() - espaco - cw >= margem:
                x = r.left() - espaco - cw
                y = r.center().y() - ch // 2
            else:
                x = r.center().x() - cw // 2
                y = margem
        else:
            x = (w_tot - cw) // 2
            y = (h_tot - ch) // 2

        x = max(margem, min(x, w_tot - cw - margem))
        y = max(margem, min(y, h_tot - ch - margem))
        self.card.move(x, y)
        self.update()

    def _passo_anterior(self) -> None:
        if self._indice > 0:
            self._mostrar_passo(self._indice - 1)

    def _passo_proximo(self) -> None:
        if self._indice < len(self._passos) - 1:
            self._mostrar_passo(self._indice + 1)
        else:
            self.encerrar()

    def encerrar(self) -> None:
        self.hide()
        self.concluido.emit()
        self.deleteLater()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.encerrar()
            return
        if event.key() in (Qt.Key.Key_Right, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._passo_proximo()
            return
        if event.key() == Qt.Key.Key_Left:
            self._passo_anterior()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        # Bloqueia cliques acidentais na janela enquanto o guia está aberto
        event.accept()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        caminho_fundo = QPainterPath()
        caminho_fundo.addRect(QRectF(self.rect()))

        cor_scrim = QColor(2, 6, 23, 155) if self._tema_escuro else QColor(15, 23, 42, 115)

        if self._rect_alvo.isValid():
            r_destaque = QRectF(self._rect_alvo.adjusted(-6, -6, 6, 6))
            recorte = QPainterPath()
            recorte.addRoundedRect(r_destaque, 11.0, 11.0)
            caminho_final = caminho_fundo.subtracted(recorte)

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(cor_scrim))
            p.drawPath(caminho_final)

            # Halo suave + borda nítida em torno do elemento destacado
            cor_borda = QColor("#2DD4BF" if self._tema_escuro else "#14B8A6")
            halo = QColor(cor_borda)
            halo.setAlpha(65)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(halo, 6.0))
            p.drawRoundedRect(r_destaque.adjusted(-1.5, -1.5, 1.5, 1.5), 12.5, 12.5)
            p.setPen(QPen(cor_borda, 2.2))
            p.drawRoundedRect(r_destaque, 11.0, 11.0)
        else:
            p.fillRect(self.rect(), cor_scrim)

        p.end()


class UpdateCheckerThread(QThread):
    """Thread leve em segundo plano para verificar novas versões no GitHub Releases."""

    resultadoPronto = Signal(object)

    def __init__(self, versao_atual: str = APP_VERSION, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._versao_atual = versao_atual

    def run(self) -> None:
        info = verificar_atualizacao_github(versao_atual=self._versao_atual)
        self.resultadoPronto.emit(info)


class UpdateAvailableDialog(QDialog):
    """Janela moderna de notificação de nova versão disponível (Claro / Escuro)."""

    def __init__(
        self,
        info: dict,
        tema_escuro: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.info = info
        self.acao_escolhida: str = "depois"
        self._tema_escuro = bool(tema_escuro)

        self.setWindowTitle("Atualização Disponível — LATOX WoundHeal")
        self.setModal(True)
        self.setFixedWidth(480)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)

        topo = QHBoxLayout()
        topo.setSpacing(10)

        lbl_ic = QLabel()
        lbl_ic.setFixedSize(36, 36)
        lbl_ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_ic.setObjectName("UpdateIconBadge")
        lbl_ic.setPixmap(MinimalIcons.download("#FFFFFF").pixmap(18, 18))
        topo.addWidget(lbl_ic)

        col_tit = QVBoxLayout()
        col_tit.setSpacing(2)
        lbl_tit = QLabel("Nova versão disponível!")
        lbl_tit.setObjectName("UpdateTitle")
        col_tit.addWidget(lbl_tit)

        v_atu = info.get("versao_atual", APP_VERSION)
        v_nova = info.get("versao_nova", "")
        lbl_ver = QLabel(f"Você está na v{v_atu}  →  Nova versão v{v_nova}")
        lbl_ver.setObjectName("UpdateVersionBadge")
        lbl_ver.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        col_tit.addWidget(lbl_ver)
        topo.addLayout(col_tit, 1)
        lay.addLayout(topo)

        nome_arq = str(info.get("nome_arquivo") or "").strip()
        if nome_arq:
            lbl_arq = QLabel(f"Instalador pronto para o seu sistema: {nome_arq}")
            lbl_arq.setObjectName("UpdateSub")
            lbl_arq.setWordWrap(True)
            lay.addWidget(lbl_arq)

        notas = str(info.get("notas") or "").strip()
        if notas:
            lbl_nov = QLabel("Novidades desta versão:")
            lbl_nov.setObjectName("UpdateSub")
            lay.addWidget(lbl_nov)

            txt_notas = QPlainTextEdit()
            txt_notas.setObjectName("UpdateNotes")
            txt_notas.setReadOnly(True)
            txt_notas.setPlainText(notas)
            txt_notas.setMaximumHeight(140)
            lay.addWidget(txt_notas)
        else:
            lbl_desc = QLabel(
                "Uma nova versão do LATOX WoundHeal já está disponível no GitHub com melhorias e correções."
            )
            lbl_desc.setObjectName("UpdateSub")
            lbl_desc.setWordWrap(True)
            lay.addWidget(lbl_desc)

        botoes = QHBoxLayout()
        botoes.setSpacing(8)

        self.btn_ignorar = QPushButton("Ignorar esta versão")
        self.btn_ignorar.setObjectName("UpdateGhostBtn")
        self.btn_ignorar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ignorar.clicked.connect(self._ao_ignorar)
        botoes.addWidget(self.btn_ignorar)

        botoes.addStretch(1)

        self.btn_depois = QPushButton("Lembrar Depois")
        self.btn_depois.setObjectName("UpdateSecBtn")
        self.btn_depois.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_depois.clicked.connect(self.reject)
        botoes.addWidget(self.btn_depois)

        self.btn_baixar = QPushButton("Baixar Atualização")
        self.btn_baixar.setIcon(MinimalIcons.download("#FFFFFF"))
        self.btn_baixar.setObjectName("UpdatePriBtn")
        self.btn_baixar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_baixar.clicked.connect(self._ao_baixar)
        botoes.addWidget(self.btn_baixar)

        lay.addLayout(botoes)
        self._aplicar_estilo()

    def _aplicar_estilo(self) -> None:
        if self._tema_escuro:
            self.setStyleSheet(
                """
                QDialog {
                    background-color: #1E293B;
                    color: #F8FAFC;
                    font-family: "Segoe UI", sans-serif;
                }
                QLabel#UpdateIconBadge {
                    background-color: #0D9488;
                    border-radius: 10px;
                }
                QLabel#UpdateTitle {
                    font-size: 16px;
                    font-weight: 700;
                    color: #F8FAFC;
                }
                QLabel#UpdateVersionBadge {
                    background-color: #134E4A;
                    color: #99F6E4;
                    border: 1px solid #0F766E;
                    border-radius: 7px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 700;
                }
                QLabel#UpdateSub {
                    font-size: 12.5px;
                    color: #CBD5E1;
                }
                QPlainTextEdit#UpdateNotes {
                    background-color: #0F172A;
                    color: #E2E8F0;
                    border: 1px solid #334155;
                    border-radius: 8px;
                    padding: 8px;
                    font-size: 12px;
                }
                QPushButton#UpdateGhostBtn {
                    background: transparent;
                    border: none;
                    color: #94A3B8;
                    font-size: 12px;
                    font-weight: 600;
                    padding: 6px 8px;
                }
                QPushButton#UpdateGhostBtn:hover {
                    color: #F8FAFC;
                }
                QPushButton#UpdateSecBtn {
                    background-color: #273449;
                    border: 1px solid #3E4F69;
                    border-radius: 8px;
                    color: #E2E8F0;
                    font-size: 12.5px;
                    font-weight: 600;
                    padding: 7px 13px;
                }
                QPushButton#UpdateSecBtn:hover {
                    background-color: #334155;
                }
                QPushButton#UpdatePriBtn {
                    background-color: #0D9488;
                    border: 1px solid #14B8A6;
                    border-radius: 8px;
                    color: #FFFFFF;
                    font-size: 12.5px;
                    font-weight: 700;
                    padding: 7px 14px;
                }
                QPushButton#UpdatePriBtn:hover {
                    background-color: #14B8A6;
                }
                """
            )
        else:
            self.setStyleSheet(
                """
                QDialog {
                    background-color: #FFFFFF;
                    color: #0F172A;
                    font-family: "Segoe UI", sans-serif;
                }
                QLabel#UpdateIconBadge {
                    background-color: #006370;
                    border-radius: 10px;
                }
                QLabel#UpdateTitle {
                    font-size: 16px;
                    font-weight: 700;
                    color: #0F172A;
                }
                QLabel#UpdateVersionBadge {
                    background-color: #E6F4F6;
                    color: #00525E;
                    border: 1px solid #B5DCE1;
                    border-radius: 7px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 700;
                }
                QLabel#UpdateSub {
                    font-size: 12.5px;
                    color: #334155;
                }
                QPlainTextEdit#UpdateNotes {
                    background-color: #F8FAFC;
                    color: #1E293B;
                    border: 1px solid #CBD5E1;
                    border-radius: 8px;
                    padding: 8px;
                    font-size: 12px;
                }
                QPushButton#UpdateGhostBtn {
                    background: transparent;
                    border: none;
                    color: #64748B;
                    font-size: 12px;
                    font-weight: 600;
                    padding: 6px 8px;
                }
                QPushButton#UpdateGhostBtn:hover {
                    color: #0F172A;
                }
                QPushButton#UpdateSecBtn {
                    background-color: #F8FAFC;
                    border: 1px solid #CBD5E1;
                    border-radius: 8px;
                    color: #1E293B;
                    font-size: 12.5px;
                    font-weight: 600;
                    padding: 7px 13px;
                }
                QPushButton#UpdateSecBtn:hover {
                    background-color: #F1F5F9;
                }
                QPushButton#UpdatePriBtn {
                    background-color: #006370;
                    border: 1px solid #00525E;
                    border-radius: 8px;
                    color: #FFFFFF;
                    font-size: 12.5px;
                    font-weight: 700;
                    padding: 7px 14px;
                }
                QPushButton#UpdatePriBtn:hover {
                    background-color: #007786;
                }
                """
            )

    def _ao_ignorar(self) -> None:
        self.acao_escolhida = "ignorar"
        self.accept()

    def _ao_baixar(self) -> None:
        self.acao_escolhida = "baixar"
        url = str(self.info.get("url_download") or self.info.get("url_pagina") or "").strip()
        if url:
            QDesktopServices.openUrl(QUrl(url))
        self.accept()


class LatoxWoundHealWindow(QMainWindow):
    """Janela principal do aplicativo Desktop LATOX WoundHeal."""

    COL_OK = 0
    COL_ARQUIVO = 1
    COL_GRUPO = 2
    COL_POCO = 3
    COL_TEMPO = 4
    COL_AREA_UM2 = 5
    COL_AREA_MM2 = 6
    COL_OBS = 7

    MAX_HISTORICO_UNDO = 80

    def __init__(
        self,
        caminho_sessao_inicial: Optional[str] = None,
        suprimir_tutorial: bool = False,
        verificar_atualizacoes: bool = True,
    ) -> None:
        super().__init__()
        self.session = AssaySession()
        self.indice_imagem_atual: int = -1
        self.poligono_em_aberto: List[Tuple[float, float]] = []
        self._bloqueio_ui: bool = False
        self._suprimir_tutorial: bool = bool(suprimir_tutorial)
        self._verificar_atualizacoes: bool = bool(verificar_atualizacoes)
        self._preferencias: dict = carregar_preferencias_usuario()
        self.tema_escuro: bool = bool(self._preferencias.get("tema_escuro", False))
        self._overlay_tutorial: Optional["TutorialCoachOverlay"] = None
        self._thread_update: Optional[UpdateCheckerThread] = None
        self._info_atualizacao: Optional[dict] = None
        self._exibir_dialogo_update_apos_tutorial: bool = False

        # Histórico completo de Desfazer (Ctrl+Z) e Refazer (Ctrl+Y)
        self._pilha_undo: List[dict] = []
        self._pilha_redo: List[dict] = []
        self._estado_confirmado: dict = {}
        self._em_transacao_continua: bool = False
        self._timer_fim_continuo = QTimer(self)
        self._timer_fim_continuo.setSingleShot(True)
        self._timer_fim_continuo.setInterval(400)
        self._timer_fim_continuo.timeout.connect(self._encerrar_transacao_continua)

        self._timer_autosave = QTimer(self)
        self._timer_autosave.setSingleShot(True)
        self._timer_autosave.setInterval(1500)
        self._timer_autosave.timeout.connect(self.session.salvar_autosave)

        self._configurar_janela()
        self._construir_interface()
        self._aplicar_tema(self.tema_escuro, salvar=False)
        self._configurar_atalhos()
        self._reiniciar_historico_undo()
        self._atualizar_estado_interface()

        app_inst = QApplication.instance()
        if app_inst is not None:
            app_inst.installEventFilter(self)

        if caminho_sessao_inicial and os.path.isfile(caminho_sessao_inicial):
            QTimer.singleShot(
                150,
                lambda: self._inicializar_pos_abertura(caminho_sessao_inicial),
            )
        else:
            QTimer.singleShot(250, lambda: self._inicializar_pos_abertura(None))

    # ------------------------------------------------------------------
    # CONFIGURAÇÃO VISUAL E ESTILO FLUENT WINDOWS 11 (CLARO / ESCURO)
    # ------------------------------------------------------------------
    def _configurar_janela(self) -> None:
        self.setWindowTitle(f"LATOX WoundHeal v{APP_VERSION} — Análise de Migração Celular")
        self.resize(1380, 860)
        self.setMinimumSize(1080, 700)
        self.setAcceptDrops(True)

        candidatos_icone = (
            [os.path.join("assets", "latox_icon.ico"), os.path.join("assets", "latox_snake_icon.png")]
            if sys.platform == "win32"
            else [os.path.join("assets", "latox_snake_icon.png"), os.path.join("assets", "latox_icon.ico")]
        )
        for rel_ic in candidatos_icone:
            caminho_icone = resource_path(rel_ic)
            if os.path.isfile(caminho_icone):
                self.setWindowIcon(QIcon(caminho_icone))
                break

    def _aplicar_barra_titulo_windows(self, escuro: bool) -> None:
        """Ativa ou desativa a barra de título escura nativa do Windows 11/10 via DWM."""
        if sys.platform != "win32":
            return
        try:
            import ctypes

            hwnd = int(self.winId())
            valor = ctypes.c_int(1 if escuro else 0)
            dwmapi = ctypes.windll.dwmapi
            res = dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(valor), ctypes.sizeof(valor))
            if res != 0:
                dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(valor), ctypes.sizeof(valor))
        except Exception:
            pass

    def _aplicar_estilo_windows11(self, escuro: bool = False) -> None:
        if escuro:
            qss = """
            QMainWindow, QWidget#RootCanvas {
                background-color: #0F172A;
                font-family: "Segoe UI", sans-serif;
                color: #F1F5F9;
            }
            QFrame#Win11Card {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 14px;
            }
            QFrame#HeaderCard {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 14px;
            }
            QFrame#BrandPill {
                background-color: #006370;
                border-radius: 10px;
            }
            QFrame#SubtleBanner {
                background-color: #162436;
                border: 1px solid #2A4359;
                border-radius: 10px;
            }
            QFrame#DropZone {
                background-color: #131C2E;
                border: 2px dashed #475569;
                border-radius: 16px;
            }
            QFrame#SubtleDivider {
                background-color: #334155;
                max-height: 1px;
                border: none;
            }
            QLabel {
                color: #E2E8F0;
            }
            QLabel#CardTitle {
                font-size: 15px;
                font-weight: 600;
                color: #F8FAFC;
            }
            QLabel#WelcomeTitle {
                font-size: 18px;
                font-weight: 700;
                color: #F8FAFC;
            }
            QLabel#SectionLabel {
                font-size: 12px;
                font-weight: 600;
                color: #94A3B8;
            }
            QLabel#MutedText {
                font-size: 12px;
                color: #94A3B8;
            }
            QLabel#TinyMutedText {
                font-size: 11px;
                color: #94A3B8;
            }
            QLabel#BannerText {
                font-size: 12px;
                color: #E2E8F0;
            }
            QLabel#AreaMetricBadge {
                background-color: #134E4A;
                color: #99F6E4;
                border: 1px solid #0F766E;
                border-radius: 10px;
                padding: 6px 14px;
                font-size: 14px;
                font-weight: 700;
            }
            QLabel#StatusBadgeSaved {
                background-color: #064E3B;
                color: #6EE7B7;
                border: 1px solid #047857;
                border-radius: 9px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 600;
            }
            QLabel#StatusBadgeDirty {
                background-color: #451A03;
                color: #FCD34D;
                border: 1px solid #92400E;
                border-radius: 9px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 600;
            }
            QLineEdit, QDoubleSpinBox, QSpinBox {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-bottom: 2px solid #475569;
                border-radius: 8px;
                padding: 5px 10px;
                font-size: 13px;
                color: #F8FAFC;
                selection-background-color: #0D9488;
                selection-color: #FFFFFF;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus {
                background-color: #0B1220;
                border: 1px solid #2DD4BF;
                border-bottom: 2px solid #2DD4BF;
            }
            QLineEdit#ProjectTitleEdit {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 6px;
                font-size: 16px;
                font-weight: 700;
                color: #F8FAFC;
                padding: 2px 6px;
            }
            QLineEdit#ProjectTitleEdit:hover, QLineEdit#ProjectTitleEdit:focus {
                background-color: #0F172A;
                border: 1px solid #475569;
            }
            QPushButton {
                background-color: #273449;
                border: 1px solid #3E4F69;
                border-radius: 8px;
                padding: 7px 14px;
                font-size: 13px;
                font-weight: 600;
                color: #F1F5F9;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #64748B;
            }
            QPushButton:pressed {
                background-color: #1E293B;
            }
            QPushButton:disabled {
                background-color: #1A2436;
                color: #475569;
                border-color: #263244;
            }
            QPushButton#PrimaryBtn {
                background-color: #0D9488;
                border: 1px solid #0F766E;
                color: #FFFFFF;
            }
            QPushButton#PrimaryBtn:hover {
                background-color: #14B8A6;
            }
            QPushButton#PrimaryBtn:pressed {
                background-color: #0F766E;
            }
            QPushButton#PrimaryBtn:disabled {
                background-color: #334155;
                border-color: #334155;
                color: #64748B;
            }
            QPushButton#DangerBtn {
                background-color: #3B1821;
                border: 1px solid #7F1D1D;
                color: #FCA5A5;
            }
            QPushButton#DangerBtn:hover {
                background-color: #4C1D29;
                border-color: #991B1B;
            }
            QPushButton#DangerBtn:disabled {
                background-color: #1A2436;
                border-color: #263244;
                color: #475569;
            }
            QPushButton#CheckOkBtn {
                background-color: #273449;
                border: 1px solid #3E4F69;
                border-radius: 9px;
                padding: 6px 13px;
                font-size: 13px;
                font-weight: 600;
                color: #E2E8F0;
            }
            QPushButton#CheckOkBtn:hover {
                background-color: #064E3B;
                border-color: #10B981;
                color: #6EE7B7;
            }
            QPushButton#CheckOkBtn:checked {
                background-color: #059669;
                border: 1px solid #10B981;
                color: #FFFFFF;
            }
            QPushButton#CheckOkBtn:checked:hover {
                background-color: #047857;
            }
            QPushButton#NextOkBtn {
                background-color: #064E3B;
                border: 1px solid #059669;
                border-radius: 8px;
                padding: 7px 14px;
                font-size: 13px;
                font-weight: 600;
                color: #6EE7B7;
            }
            QPushButton#NextOkBtn:hover {
                background-color: #065F46;
            }
            QPushButton#NextOkBtn:disabled {
                background-color: #1A2436;
                border-color: #263244;
                color: #475569;
            }
            QPushButton#NavTabBtn {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 9px;
                padding: 8px 14px;
                font-size: 13px;
                font-weight: 600;
                color: #CBD5E1;
                text-align: left;
            }
            QPushButton#NavTabBtn:hover {
                background-color: #273449;
            }
            QPushButton#NavTabBtn:checked {
                background-color: #134E4A;
                border: 1px solid #0F766E;
                color: #99F6E4;
            }
            QPushButton#ModeSegBtn {
                background-color: #273449;
                border: 1px solid #3E4F69;
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
                color: #E2E8F0;
            }
            QPushButton#ModeSegBtn:checked {
                background-color: #0D9488;
                border-color: #14B8A6;
                color: #FFFFFF;
            }
            QPushButton#SmallToolBtn {
                background-color: #273449;
                border: 1px solid #3E4F69;
                border-radius: 7px;
                padding: 4px 8px;
                font-size: 11px;
                font-weight: 600;
                color: #E2E8F0;
            }
            QPushButton#SmallToolBtn:hover {
                background-color: #134E4A;
                border-color: #2DD4BF;
                color: #99F6E4;
            }
            QPushButton#UpdateAlertBtn {
                background-color: #134E4A;
                border: 1px solid #2DD4BF;
                border-radius: 9px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 700;
                color: #99F6E4;
            }
            QPushButton#UpdateAlertBtn:hover {
                background-color: #0D9488;
                color: #FFFFFF;
            }
            QLineEdit#PhotoNameEdit {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 6px;
                font-size: 15px;
                font-weight: 600;
                color: #F8FAFC;
                padding: 2px 6px;
            }
            QLineEdit#PhotoNameEdit:hover, QLineEdit#PhotoNameEdit:focus {
                background-color: #0F172A;
                border: 1px solid #2DD4BF;
            }
            QTreeWidget {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 10px;
                padding: 4px;
                outline: none;
                color: #F1F5F9;
                show-decoration-selected: 0;
            }
            QTreeWidget::item {
                background-color: transparent;
                border: none;
                padding: 1px;
            }
            QTreeWidget::branch, QTreeWidget::branch:selected, QTreeWidget::branch:hover {
                background-color: transparent;
            }
            QMenu {
                background-color: #1E293B;
                border: 1px solid #475569;
                border-radius: 8px;
                padding: 4px;
                font-size: 12px;
                color: #F1F5F9;
            }
            QMenu::item {
                padding: 6px 18px;
                border-radius: 5px;
            }
            QMenu::item:selected {
                background-color: #134E4A;
                color: #99F6E4;
            }
            QMenu::separator {
                height: 1px;
                background: #334155;
                margin: 4px 8px;
            }
            QSlider::groove:horizontal {
                border: none;
                height: 6px;
                background: #334155;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #14B8A6;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #0F172A;
                border: 3px solid #2DD4BF;
                width: 14px;
                height: 14px;
                margin: -6px 0;
                border-radius: 9px;
            }
            QSlider::handle:horizontal:hover {
                background: #134E4A;
            }
            QTableWidget {
                background-color: #0F172A;
                alternate-background-color: #151F32;
                border: 1px solid #334155;
                border-radius: 10px;
                gridline-color: #273449;
                selection-background-color: #134E4A;
                selection-color: #F8FAFC;
                color: #F1F5F9;
                font-size: 13px;
            }
            QTableCornerButton::section {
                background-color: #1E293B;
                border: none;
                border-bottom: 2px solid #334155;
                border-right: 1px solid #334155;
            }
            QHeaderView {
                background-color: #1E293B;
                border: none;
            }
            QHeaderView::section {
                background-color: #1E293B;
                color: #E2E8F0;
                font-weight: 700;
                font-size: 12px;
                border: none;
                border-bottom: 2px solid #334155;
                border-right: 1px solid #273449;
                padding: 7px 8px;
            }
            QScrollBar:vertical, QScrollBar:horizontal {
                background: #0F172A;
                width: 10px;
                height: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
                background: #334155;
                border-radius: 5px;
                min-height: 24px;
                min-width: 24px;
            }
            QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {
                background: #475569;
            }
            QScrollBar::add-line, QScrollBar::sub-line {
                width: 0px;
                height: 0px;
            }
            QToolTip {
                background-color: #0F172A;
                color: #F8FAFC;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 5px 8px;
                font-size: 12px;
            }
            QMessageBox {
                background-color: #1E293B;
                color: #F1F5F9;
            }
            QMessageBox QLabel {
                color: #F1F5F9;
            }
            """
        else:
            qss = """
            QMainWindow, QWidget#RootCanvas {
                background-color: #EEF3F9;
                font-family: "Segoe UI", sans-serif;
                color: #0F172A;
            }
            QFrame#Win11Card {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            QFrame#HeaderCard {
                background-color: #FFFFFF;
                border: 1px solid #DCE5F0;
                border-radius: 14px;
            }
            QFrame#BrandPill {
                background-color: #006370;
                border-radius: 10px;
            }
            QFrame#SubtleBanner {
                background-color: #F1F7F9;
                border: 1px solid #CBE4E8;
                border-radius: 10px;
            }
            QFrame#DropZone {
                background-color: #F8FAFC;
                border: 2px dashed #94A3B8;
                border-radius: 16px;
            }
            QFrame#SubtleDivider {
                background-color: #E2E8F0;
                max-height: 1px;
                border: none;
            }
            QLabel {
                color: #0F172A;
            }
            QLabel#CardTitle {
                font-size: 15px;
                font-weight: 600;
                color: #0F172A;
            }
            QLabel#WelcomeTitle {
                font-size: 18px;
                font-weight: 700;
                color: #0F172A;
            }
            QLabel#SectionLabel {
                font-size: 12px;
                font-weight: 600;
                color: #475569;
            }
            QLabel#MutedText {
                font-size: 12px;
                color: #64748B;
            }
            QLabel#TinyMutedText {
                font-size: 11px;
                color: #64748B;
            }
            QLabel#BannerText {
                font-size: 12px;
                color: #0F172A;
            }
            QLabel#AreaMetricBadge {
                background-color: #E6F4F6;
                color: #00525E;
                border: 1px solid #B5DCE1;
                border-radius: 10px;
                padding: 6px 14px;
                font-size: 14px;
                font-weight: 700;
            }
            QLabel#StatusBadgeSaved {
                background-color: #ECFDF5;
                color: #047857;
                border: 1px solid #A7F3D0;
                border-radius: 9px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 600;
            }
            QLabel#StatusBadgeDirty {
                background-color: #FFFBEB;
                color: #B45309;
                border: 1px solid #FDE68A;
                border-radius: 9px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 600;
            }
            QLineEdit, QDoubleSpinBox, QSpinBox {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-bottom: 2px solid #94A3B8;
                border-radius: 8px;
                padding: 5px 10px;
                font-size: 13px;
                color: #0F172A;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus {
                background-color: #FFFFFF;
                border: 1px solid #006370;
                border-bottom: 2px solid #006370;
            }
            QLineEdit#ProjectTitleEdit {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 6px;
                font-size: 16px;
                font-weight: 700;
                color: #0F172A;
                padding: 2px 6px;
            }
            QLineEdit#ProjectTitleEdit:hover, QLineEdit#ProjectTitleEdit:focus {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
            }
            QPushButton {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                padding: 7px 14px;
                font-size: 13px;
                font-weight: 600;
                color: #1E293B;
            }
            QPushButton:hover {
                background-color: #F1F5F9;
                border-color: #94A3B8;
            }
            QPushButton:pressed {
                background-color: #E2E8F0;
            }
            QPushButton:disabled {
                background-color: #F1F5F9;
                color: #94A3B8;
                border-color: #E2E8F0;
            }
            QPushButton#PrimaryBtn {
                background-color: #006370;
                border: 1px solid #00525E;
                color: #FFFFFF;
            }
            QPushButton#PrimaryBtn:hover {
                background-color: #007786;
            }
            QPushButton#PrimaryBtn:pressed {
                background-color: #004E59;
            }
            QPushButton#PrimaryBtn:disabled {
                background-color: #94A3B8;
                border-color: #94A3B8;
                color: #E2E8F0;
            }
            QPushButton#DangerBtn {
                background-color: #FEF2F2;
                border: 1px solid #FECACA;
                color: #B91C1C;
            }
            QPushButton#DangerBtn:hover {
                background-color: #FEE2E2;
            }
            QPushButton#CheckOkBtn {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-radius: 9px;
                padding: 6px 13px;
                font-size: 13px;
                font-weight: 600;
                color: #334155;
            }
            QPushButton#CheckOkBtn:hover {
                background-color: #ECFDF5;
                border-color: #6EE7B7;
                color: #047857;
            }
            QPushButton#CheckOkBtn:checked {
                background-color: #059669;
                border: 1px solid #047857;
                color: #FFFFFF;
            }
            QPushButton#CheckOkBtn:checked:hover {
                background-color: #047857;
            }
            QPushButton#NextOkBtn {
                background-color: #ECFDF5;
                border: 1px solid #6EE7B7;
                border-radius: 8px;
                padding: 7px 14px;
                font-size: 13px;
                font-weight: 600;
                color: #047857;
            }
            QPushButton#NextOkBtn:hover {
                background-color: #D1FAE5;
            }
            QPushButton#NavTabBtn {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 9px;
                padding: 8px 14px;
                font-size: 13px;
                font-weight: 600;
                color: #475569;
                text-align: left;
            }
            QPushButton#NavTabBtn:hover {
                background-color: #F1F5F9;
            }
            QPushButton#NavTabBtn:checked {
                background-color: #E6F4F6;
                border: 1px solid #B5DCE1;
                color: #00525E;
            }
            QPushButton#ModeSegBtn {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
                color: #334155;
            }
            QPushButton#ModeSegBtn:checked {
                background-color: #006370;
                border-color: #00525E;
                color: #FFFFFF;
            }
            QPushButton#SmallToolBtn {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-radius: 7px;
                padding: 4px 8px;
                font-size: 11px;
                font-weight: 600;
                color: #1E293B;
            }
            QPushButton#SmallToolBtn:hover {
                background-color: #E6F4F6;
                border-color: #7CC4CE;
                color: #004E59;
            }
            QPushButton#UpdateAlertBtn {
                background-color: #E6F4F6;
                border: 1px solid #006370;
                border-radius: 9px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 700;
                color: #00525E;
            }
            QPushButton#UpdateAlertBtn:hover {
                background-color: #006370;
                color: #FFFFFF;
            }
            QLineEdit#PhotoNameEdit {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 6px;
                font-size: 15px;
                font-weight: 600;
                color: #0F172A;
                padding: 2px 6px;
            }
            QLineEdit#PhotoNameEdit:hover, QLineEdit#PhotoNameEdit:focus {
                background-color: #F8FAFC;
                border: 1px solid #006370;
            }
            QTreeWidget {
                background-color: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
                padding: 4px;
                outline: none;
                show-decoration-selected: 0;
            }
            QTreeWidget::item {
                background-color: transparent;
                border: none;
                padding: 1px;
            }
            QTreeWidget::branch, QTreeWidget::branch:selected, QTreeWidget::branch:hover {
                background-color: transparent;
            }
            QMenu {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                padding: 4px;
                font-size: 12px;
                color: #0F172A;
            }
            QMenu::item {
                padding: 6px 18px;
                border-radius: 5px;
            }
            QMenu::item:selected {
                background-color: #E6F4F6;
                color: #004E59;
            }
            QSlider::groove:horizontal {
                border: none;
                height: 6px;
                background: #CBD5E1;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #006370;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #FFFFFF;
                border: 3px solid #006370;
                width: 14px;
                height: 14px;
                margin: -6px 0;
                border-radius: 9px;
            }
            QSlider::handle:horizontal:hover {
                background: #E6F4F6;
            }
            QTableWidget {
                background-color: #FFFFFF;
                alternate-background-color: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
                gridline-color: #E2E8F0;
                selection-background-color: #D6EEF1;
                selection-color: #0F172A;
                font-size: 13px;
            }
            QHeaderView::section {
                background-color: #F1F5F9;
                color: #1E293B;
                font-weight: 700;
                font-size: 12px;
                border: none;
                border-bottom: 2px solid #CBD5E1;
                border-right: 1px solid #E2E8F0;
                padding: 7px 8px;
            }
            QToolTip {
                background-color: #FFFFFF;
                color: #0F172A;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 5px 8px;
                font-size: 12px;
            }
            """
        self.setStyleSheet(qss)

    def _aplicar_tema(self, escuro: bool, salvar: bool = True) -> None:
        self.tema_escuro = bool(escuro)
        self._aplicar_estilo_windows11(self.tema_escuro)
        self._aplicar_barra_titulo_windows(self.tema_escuro)

        if hasattr(self, "toggle_tema_escuro"):
            self.toggle_tema_escuro.blockSignals(True)
            self.toggle_tema_escuro.setChecked(self.tema_escuro)
            self.toggle_tema_escuro.set_thumb_pos(1.0 if self.tema_escuro else 0.0)
            self.toggle_tema_escuro.definir_tema(self.tema_escuro)
            self.toggle_tema_escuro.blockSignals(False)

        for sw_attr in ("toggle_ocular", "toggle_inverter"):
            sw = getattr(self, sw_attr, None)
            if sw is not None:
                sw.definir_tema(self.tema_escuro)

        if hasattr(self, "arvore_imagens"):
            self.arvore_imagens.definir_tema(self.tema_escuro)

        self._atualizar_icones_tema()
        if hasattr(self, "tabela_resultados"):
            if hasattr(self, "_delegate_ok_tabela"):
                self._delegate_ok_tabela.definir_tema(self.tema_escuro)
            self._atualizar_tabelas_interface()
        if self._overlay_tutorial is not None:
            self._overlay_tutorial.definir_tema(self.tema_escuro)

        if salvar:
            self._preferencias["tema_escuro"] = self.tema_escuro
            salvar_preferencias_usuario(self._preferencias)

    def _atualizar_icones_tema(self) -> None:
        esc = self.tema_escuro
        cor_ic = "#E2E8F0" if esc else "#1E293B"
        cor_ic_suave = "#CBD5E1" if esc else "#334155"
        cor_busca = "#94A3B8" if esc else "#64748B"
        cor_perigo = "#FCA5A5" if esc else "#B91C1C"
        cor_ok_next = "#6EE7B7" if esc else "#047857"
        cor_tab_ativo = "#99F6E4" if esc else "#00525E"
        cor_tab_bg = "#134E4A" if esc else "#FFFFFF"

        if hasattr(self, "btn_undo"):
            self.btn_undo.setIcon(MinimalIcons.undo(cor_ic_suave))
            self.btn_redo.setIcon(MinimalIcons.redo(cor_ic_suave))
            self.btn_abrir_sessao.setIcon(MinimalIcons.folder(cor_ic_suave))
            self.btn_add_fotos_top.setIcon(MinimalIcons.plus(cor_ic))
        if hasattr(self, "btn_atualizacao_disponivel") and self._info_atualizacao:
            self.btn_atualizacao_disponivel.setIcon(
                MinimalIcons.download("#99F6E4" if esc else "#00525E")
            )

        if hasattr(self, "btn_vista_imagens"):
            img_ativa = self.btn_vista_imagens.isChecked()
            self.btn_vista_imagens.setIcon(
                MinimalIcons.sliders(cor_tab_ativo if img_ativa else cor_ic_suave, bg_dot=cor_tab_bg if img_ativa else ("#1E293B" if esc else "#FFFFFF"))
            )
            self.btn_vista_tabela.setIcon(
                MinimalIcons.table(cor_tab_ativo if not img_ativa else cor_ic_suave)
            )

        if hasattr(self, "btn_importar_pasta"):
            self.btn_importar_pasta.setIcon(MinimalIcons.plus(cor_ic))
        if hasattr(self, "act_busca_fotos"):
            self.act_busca_fotos.setIcon(MinimalIcons.search(cor_busca))
        if hasattr(self, "btn_novo_grupo"):
            self.btn_novo_grupo.setIcon(MinimalIcons.folder(cor_ic, plus_sign=True))
            self.btn_agrupar_sel.setIcon(MinimalIcons.folder(cor_ic, plus_sign=False))
            self.btn_desagrupar_sel.setIcon(MinimalIcons.ungroup(cor_ic))
            self.btn_remover_foto.setIcon(MinimalIcons.trash(cor_perigo))

        if hasattr(self, "lbl_icone_tema"):
            ic_tema = MinimalIcons.moon("#5EEAD4") if esc else MinimalIcons.sun("#D97706")
            self.lbl_icone_tema.setPixmap(ic_tema.pixmap(16, 16))
        if hasattr(self, "btn_tutorial"):
            self.btn_tutorial.setIcon(MinimalIcons.help_circle(cor_ic_suave))

        if hasattr(self, "lbl_logo_grande"):
            nome_logo = "latox_wordmark_white.png" if esc else "latox_wordmark_teal.png"
            caminho_logo = resource_path(os.path.join("assets", nome_logo))
            if os.path.isfile(caminho_logo):
                self.lbl_logo_grande.setPixmap(
                    QPixmap(caminho_logo).scaledToWidth(
                        230, Qt.TransformationMode.SmoothTransformation
                    )
                )
        if hasattr(self, "btn_abrir_vazio"):
            self.btn_abrir_vazio.setIcon(MinimalIcons.folder(cor_ic_suave))

        if hasattr(self, "btn_analise_ok"):
            self._atualizar_visual_botao_ok(self.btn_analise_ok.isChecked())
        if hasattr(self, "btn_modo_manual"):
            man_ativo = self.btn_modo_manual.isChecked()
            self.btn_modo_manual.setIcon(
                MinimalIcons.polygon("#FFFFFF" if man_ativo else cor_ic_suave)
            )
        if hasattr(self, "btn_limpar_poly"):
            self.btn_limpar_poly.setIcon(MinimalIcons.trash(cor_perigo))
        if hasattr(self, "btn_ok_e_proxima"):
            self.btn_ok_e_proxima.setIcon(MinimalIcons.check_circle(cor_ok_next, filled=False))

        if hasattr(self, "btn_nova_linha"):
            self.btn_nova_linha.setIcon(MinimalIcons.plus(cor_ic))
            self.btn_excluir_linha.setIcon(MinimalIcons.trash(cor_perigo))

    def _ao_alternar_modo_escuro(self, ligado: bool) -> None:
        self._aplicar_tema(ligado, salvar=True)

    # ------------------------------------------------------------------
    # CONSTRUÇÃO DOS COMPONENTES DA INTERFACE
    # ------------------------------------------------------------------
    def _construir_interface(self) -> None:
        root = QWidget()
        root.setObjectName("RootCanvas")
        self.setCentralWidget(root)

        layout_raiz = QVBoxLayout(root)
        layout_raiz.setContentsMargins(14, 12, 14, 14)
        layout_raiz.setSpacing(12)

        # 1. Barra Superior (Header Card com Logo LATOX e Ações de Sessão)
        layout_raiz.addWidget(self._criar_header_card())

        # 2. Área Central: Splitter (Sidebar Navegador do Projeto | Área Principal)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(10)
        splitter.setChildrenCollapsible(False)

        splitter.addWidget(self._criar_sidebar_navegador())
        splitter.addWidget(self._criar_painel_principal())
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([310, 1040])

        layout_raiz.addWidget(splitter, 1)

    def _criar_header_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("HeaderCard")
        aplicar_sombra_card(card, blur=18, dy=2, alpha=15)

        lay = QHBoxLayout(card)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(12)

        # Cápsula com a Logo oficial LATOX
        pill_logo = QFrame()
        pill_logo.setObjectName("BrandPill")
        lay_logo = QHBoxLayout(pill_logo)
        lay_logo.setContentsMargins(12, 7, 12, 7)
        lbl_logo = QLabel()
        caminho_wordmark = resource_path(os.path.join("assets", "latox_wordmark_white.png"))
        if os.path.isfile(caminho_wordmark):
            pm_logo = QPixmap(caminho_wordmark).scaledToHeight(
                24, Qt.TransformationMode.SmoothTransformation
            )
            lbl_logo.setPixmap(pm_logo)
        else:
            lbl_logo.setText("LATOX")
            lbl_logo.setStyleSheet("color: white; font-weight: 800; font-size: 16px;")
        lay_logo.addWidget(lbl_logo)
        lay.addWidget(pill_logo)

        # Título editável do projeto + status da sessão
        col_titulo = QVBoxLayout()
        col_titulo.setSpacing(1)
        linha_tit = QHBoxLayout()
        linha_tit.setSpacing(8)

        self.edit_titulo_projeto = QLineEdit(self.session.titulo_ensaio)
        self.edit_titulo_projeto.setCursorPosition(0)
        self.edit_titulo_projeto.setObjectName("ProjectTitleEdit")
        self.edit_titulo_projeto.setPlaceholderText("Nome do Ensaio...")
        self.edit_titulo_projeto.setMinimumWidth(160)
        self.edit_titulo_projeto.setMaximumWidth(280)
        self.edit_titulo_projeto.editingFinished.connect(self._ao_editar_titulo_projeto)
        linha_tit.addWidget(self.edit_titulo_projeto)

        self.lbl_status_sessao = QLabel("Sessão Pronta")
        self.lbl_status_sessao.setObjectName("StatusBadgeSaved")
        self.lbl_status_sessao.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        linha_tit.addWidget(self.lbl_status_sessao)
        linha_tit.addStretch(1)

        col_titulo.addLayout(linha_tit)
        lbl_sub = QLabel(f"WoundHeal Desktop v{APP_VERSION} • Análise Automatizada de Migração Celular")
        lbl_sub.setObjectName("MutedText")
        col_titulo.addWidget(lbl_sub)
        lay.addLayout(col_titulo, 1)

        # Botões Desfazer (Ctrl+Z) / Refazer (Ctrl+Y) + Sessão + Upload + Excel
        self.container_undo_redo = QWidget()
        lay_ur = QHBoxLayout(self.container_undo_redo)
        lay_ur.setContentsMargins(0, 0, 0, 0)
        lay_ur.setSpacing(6)

        self.btn_undo = QPushButton()
        self.btn_undo.setIcon(MinimalIcons.undo("#334155"))
        self.btn_undo.setToolTip("Desfazer última alteração (Ctrl+Z)")
        self.btn_undo.setFixedWidth(36)
        self.btn_undo.setEnabled(False)
        self.btn_undo.clicked.connect(self.acao_desfazer_undo)
        lay_ur.addWidget(self.btn_undo)

        self.btn_redo = QPushButton()
        self.btn_redo.setIcon(MinimalIcons.redo("#334155"))
        self.btn_redo.setToolTip("Refazer alteração desfeita (Ctrl+Y)")
        self.btn_redo.setFixedWidth(36)
        self.btn_redo.setEnabled(False)
        self.btn_redo.clicked.connect(self.acao_refazer_redo)
        lay_ur.addWidget(self.btn_redo)
        lay.addWidget(self.container_undo_redo)

        self.btn_novo = QPushButton("Novo Ensaio")
        self.btn_novo.setToolTip("Iniciar um novo ensaio limpo (Ctrl+N)")
        self.btn_novo.clicked.connect(self.acao_novo_ensaio)
        lay.addWidget(self.btn_novo)

        self.btn_abrir_sessao = QPushButton("Abrir Sessão (.latox)")
        self.btn_abrir_sessao.setIcon(MinimalIcons.folder("#334155"))
        self.btn_abrir_sessao.setToolTip("Abrir projeto salvo anteriormente com todas as fotos e dados (Ctrl+O)")
        self.btn_abrir_sessao.clicked.connect(self.acao_abrir_sessao)
        lay.addWidget(self.btn_abrir_sessao)

        self.btn_salvar_sessao = QPushButton("Salvar Sessão")
        self.btn_salvar_sessao.setToolTip("Salvar todo o progresso e fotos em um arquivo .latox (Ctrl+S)")
        self.btn_salvar_sessao.clicked.connect(self.acao_salvar_sessao)
        lay.addWidget(self.btn_salvar_sessao)

        self.btn_add_fotos_top = QPushButton("Adicionar Fotos")
        self.btn_add_fotos_top.setIcon(MinimalIcons.plus("#1E293B"))
        self.btn_add_fotos_top.setToolTip("Carregar múltiplas fotos do computador")
        self.btn_add_fotos_top.clicked.connect(self.acao_adicionar_fotos)
        lay.addWidget(self.btn_add_fotos_top)

        self.btn_exportar_top = QPushButton("Exportar Excel (.xlsx)")
        self.btn_exportar_top.setObjectName("PrimaryBtn")
        self.btn_exportar_top.setIcon(MinimalIcons.download("#FFFFFF"))
        self.btn_exportar_top.setToolTip("Salvar tabela de resultados em formato Excel (Ctrl+E)")
        self.btn_exportar_top.clicked.connect(self.acao_exportar_excel)
        lay.addWidget(self.btn_exportar_top)

        return card

    def _criar_sidebar_navegador(self) -> QFrame:
        card = QFrame()
        card.setObjectName("Win11Card")
        card.setMinimumWidth(295)
        card.setMaximumWidth(395)
        aplicar_sombra_card(card)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        # Alerta discreto de nova versão (só aparece quando há atualização no GitHub)
        self.btn_atualizacao_disponivel = QPushButton("")
        self.btn_atualizacao_disponivel.setObjectName("UpdateAlertBtn")
        self.btn_atualizacao_disponivel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_atualizacao_disponivel.setVisible(False)
        self.btn_atualizacao_disponivel.setToolTip("Clique para ver novidades e baixar a nova versão")
        self.btn_atualizacao_disponivel.clicked.connect(self._abrir_dialogo_atualizacao)
        lay.addWidget(self.btn_atualizacao_disponivel)

        # Seletor de Vistas (Imagens vs. Tabela) estilo Navegador GraphPad Prism
        lbl_vistas = QLabel("ÁREA DE TRABALHO")
        lbl_vistas.setObjectName("SectionLabel")
        lay.addWidget(lbl_vistas)

        self.grupo_vistas = QButtonGroup(self)
        self.grupo_vistas.setExclusive(True)

        self.btn_vista_imagens = QPushButton("  Visualização e Ajustes")
        self.btn_vista_imagens.setIcon(MinimalIcons.sliders("#00525E"))
        self.btn_vista_imagens.setObjectName("NavTabBtn")
        self.btn_vista_imagens.setCheckable(True)
        self.btn_vista_imagens.setChecked(True)
        self.grupo_vistas.addButton(self.btn_vista_imagens, 0)
        lay.addWidget(self.btn_vista_imagens)

        self.btn_vista_tabela = QPushButton("  Tabela Editável e Excel")
        self.btn_vista_tabela.setIcon(MinimalIcons.table("#334155"))
        self.btn_vista_tabela.setObjectName("NavTabBtn")
        self.btn_vista_tabela.setCheckable(True)
        self.grupo_vistas.addButton(self.btn_vista_tabela, 1)
        lay.addWidget(self.btn_vista_tabela)

        self.grupo_vistas.idClicked.connect(self._alternar_vista_principal)

        # Configuração global da escala
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.HLine)
        sep1.setObjectName("SubtleDivider")
        lay.addWidget(sep1)

        linha_escala = QHBoxLayout()
        lbl_esc = QLabel("Escala (pixels/µm):")
        lbl_esc.setObjectName("SectionLabel")
        linha_escala.addWidget(lbl_esc)

        self.spin_escala = QDoubleSpinBox()
        self.spin_escala.setRange(0.0001, 1000.0)
        self.spin_escala.setDecimals(4)
        self.spin_escala.setSingleStep(0.05)
        self.spin_escala.setValue(self.session.escala_px_por_um)
        self.spin_escala.setToolTip("Fator de calibração da objetiva do microscópio (pixels por micrômetro).")
        self.spin_escala.valueChanged.connect(self._ao_alterar_escala)
        linha_escala.addWidget(self.spin_escala)
        lay.addLayout(linha_escala)

        # Busca estilo Windows 11 + Lista de imagens do ensaio
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setObjectName("SubtleDivider")
        lay.addWidget(sep2)

        self.container_lista_fotos = QWidget()
        lay_lista = QVBoxLayout(self.container_lista_fotos)
        lay_lista.setContentsMargins(0, 0, 0, 0)
        lay_lista.setSpacing(8)

        cab_lista = QHBoxLayout()
        self.lbl_contagem_fotos = QLabel("FOTOS (0)")
        self.lbl_contagem_fotos.setObjectName("SectionLabel")
        cab_lista.addWidget(self.lbl_contagem_fotos)
        cab_lista.addStretch()

        self.btn_importar_pasta = QPushButton("Importar Pasta")
        self.btn_importar_pasta.setIcon(MinimalIcons.plus("#1E293B"))
        self.btn_importar_pasta.setObjectName("SmallToolBtn")
        self.btn_importar_pasta.setToolTip("Importar todas as imagens de uma pasta do computador")
        self.btn_importar_pasta.clicked.connect(self.acao_adicionar_pasta)
        cab_lista.addWidget(self.btn_importar_pasta)
        lay_lista.addLayout(cab_lista)

        self.edit_busca_fotos = QLineEdit()
        self.act_busca_fotos = self.edit_busca_fotos.addAction(
            MinimalIcons.search("#64748B"), QLineEdit.ActionPosition.LeadingPosition
        )
        self.edit_busca_fotos.setPlaceholderText("Buscar foto, grupo ou poço...")
        self.edit_busca_fotos.setClearButtonEnabled(True)
        self.edit_busca_fotos.textChanged.connect(self._filtrar_lista_imagens)
        lay_lista.addWidget(self.edit_busca_fotos)

        # Barra de Agrupamento estilo Adobe Photoshop (Novo Grupo / Agrupar Ctrl+G / Desagrupar)
        barra_grupos = QHBoxLayout()
        barra_grupos.setSpacing(6)

        self.btn_novo_grupo = QPushButton("Grupo")
        self.btn_novo_grupo.setIcon(MinimalIcons.folder("#1E293B", plus_sign=True))
        self.btn_novo_grupo.setObjectName("SmallToolBtn")
        self.btn_novo_grupo.setToolTip("Criar uma nova pasta/grupo vazio para organizar fotos")
        self.btn_novo_grupo.clicked.connect(self.acao_criar_pasta_vazia)
        barra_grupos.addWidget(self.btn_novo_grupo)

        self.btn_agrupar_sel = QPushButton("Agrupar")
        self.btn_agrupar_sel.setIcon(MinimalIcons.folder("#1E293B", plus_sign=False))
        self.btn_agrupar_sel.setObjectName("SmallToolBtn")
        self.btn_agrupar_sel.setToolTip(
            "Agrupar fotos selecionadas em uma pasta (Atalho: Ctrl+G)"
        )
        self.btn_agrupar_sel.clicked.connect(self.acao_agrupar_selecao)
        barra_grupos.addWidget(self.btn_agrupar_sel)

        self.btn_desagrupar_sel = QPushButton("Desagrupar")
        self.btn_desagrupar_sel.setIcon(MinimalIcons.ungroup("#1E293B"))
        self.btn_desagrupar_sel.setObjectName("SmallToolBtn")
        self.btn_desagrupar_sel.setToolTip("Desfazer a pasta selecionada mantendo suas fotos (Ctrl+Shift+G)")
        self.btn_desagrupar_sel.clicked.connect(self.acao_desagrupar_selecao)
        barra_grupos.addWidget(self.btn_desagrupar_sel)

        lay_lista.addLayout(barra_grupos)

        lbl_dica_arvore = QLabel("Clique no check para validar • Duplo-clique renomeia")
        lbl_dica_arvore.setObjectName("TinyMutedText")
        lay_lista.addWidget(lbl_dica_arvore)

        self.arvore_imagens = PhotoshopLayerTree()
        self.arvore_imagens.itemSelectionChanged.connect(self._ao_mudar_selecao_arvore)
        self.arvore_imagens.itemChanged.connect(self._ao_renomear_item_arvore)
        self.arvore_imagens.itemExpanded.connect(self._ao_alternar_expansao_pasta)
        self.arvore_imagens.itemCollapsed.connect(self._ao_alternar_expansao_pasta)
        self.arvore_imagens.ordemHierarquiaAlterada.connect(self._sincronizar_modelo_pela_arvore)
        self.arvore_imagens.arquivosExternosSoltos.connect(self._ao_soltar_arquivos_na_arvore)
        self.arvore_imagens.checklistFotoAlternado.connect(self._ao_alternar_checklist_por_id)
        self.arvore_imagens.customContextMenuRequested.connect(self._abrir_menu_contexto_arvore)
        lay_lista.addWidget(self.arvore_imagens, 1)

        lay.addWidget(self.container_lista_fotos, 1)

        rodape_lista = QHBoxLayout()
        self.btn_remover_foto = QPushButton("Remover")
        self.btn_remover_foto.setIcon(MinimalIcons.trash("#B91C1C"))
        self.btn_remover_foto.setObjectName("DangerBtn")
        self.btn_remover_foto.setToolTip("Remover foto(s) ou grupo selecionado")
        self.btn_remover_foto.clicked.connect(self.acao_remover_selecao_arvore)
        rodape_lista.addWidget(self.btn_remover_foto)

        btn_salvar_como = QPushButton("Salvar Como...")
        btn_salvar_como.clicked.connect(lambda: self.acao_salvar_sessao(salvar_como=True))
        rodape_lista.addWidget(btn_salvar_como)
        lay.addLayout(rodape_lista)

        # Barra de Aparência (Switch Modo Escuro) + Guia Rápido (Tutorial)
        sep3 = QFrame()
        sep3.setFrameShape(QFrame.Shape.HLine)
        sep3.setObjectName("SubtleDivider")
        lay.addWidget(sep3)

        self.frame_tema_tutorial = QWidget()
        lay_tt = QHBoxLayout(self.frame_tema_tutorial)
        lay_tt.setContentsMargins(2, 2, 2, 0)
        lay_tt.setSpacing(6)

        self.lbl_icone_tema = QLabel()
        self.lbl_icone_tema.setFixedSize(16, 16)
        self.lbl_icone_tema.setPixmap(MinimalIcons.sun("#D97706").pixmap(16, 16))
        lay_tt.addWidget(self.lbl_icone_tema)

        self.toggle_tema_escuro = Win11ToggleSwitch("Modo Escuro", checked=self.tema_escuro)
        self.toggle_tema_escuro.setToolTip("Alternar entre Modo Claro e Modo Escuro")
        self.toggle_tema_escuro.toggled.connect(self._ao_alternar_modo_escuro)
        lay_tt.addWidget(self.toggle_tema_escuro)
        lay_tt.addStretch(1)

        self.btn_tutorial = QPushButton("Tutorial")
        self.btn_tutorial.setIcon(MinimalIcons.help_circle("#334155"))
        self.btn_tutorial.setObjectName("SmallToolBtn")
        self.btn_tutorial.setToolTip("Rever o guia rápido interativo de uso")
        self.btn_tutorial.clicked.connect(lambda: self.iniciar_tutorial(primeiro_uso=False))
        lay_tt.addWidget(self.btn_tutorial)

        lay.addWidget(self.frame_tema_tutorial)

        return card

    def _criar_painel_principal(self) -> QWidget:
        self.stack_principal = QStackedWidget()
        self.stack_principal.addWidget(self._criar_pagina_imagens())
        self.stack_principal.addWidget(self._criar_pagina_tabela())
        return self.stack_principal

    # ------------------------------------------------------------------
    # PÁGINA 1: VISUALIZAÇÃO E AJUSTES DE IMAGEM
    # ------------------------------------------------------------------
    def _criar_pagina_imagens(self) -> QStackedWidget:
        self.stack_imagens = QStackedWidget()

        # Estado Vazio (Boas-vindas com logo LATOX e zona Drag & Drop)
        card_vazio = QFrame()
        card_vazio.setObjectName("Win11Card")
        aplicar_sombra_card(card_vazio)
        lay_vazio = QVBoxLayout(card_vazio)
        lay_vazio.setContentsMargins(40, 40, 40, 40)

        drop_box = QFrame()
        drop_box.setObjectName("DropZone")
        lay_drop = QVBoxLayout(drop_box)
        lay_drop.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.bloco_boas_vindas = QWidget()
        lay_bloco = QVBoxLayout(self.bloco_boas_vindas)
        lay_bloco.setContentsMargins(24, 20, 24, 20)
        lay_bloco.setSpacing(14)

        self.lbl_logo_grande = QLabel()
        self.lbl_logo_grande.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caminho_logo_teal = resource_path(os.path.join("assets", "latox_wordmark_teal.png"))
        if os.path.isfile(caminho_logo_teal):
            self.lbl_logo_grande.setPixmap(
                QPixmap(caminho_logo_teal).scaledToWidth(
                    230, Qt.TransformationMode.SmoothTransformation
                )
            )
        lay_bloco.addWidget(self.lbl_logo_grande)

        lbl_boas_vindas = QLabel("Arraste e solte as fotos dos poços aqui")
        lbl_boas_vindas.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_boas_vindas.setObjectName("WelcomeTitle")
        lay_bloco.addWidget(lbl_boas_vindas)

        lbl_dica_vazio = QLabel(
            "Carregue dezenas ou centenas de imagens (.PNG, .JPG, .JPEG, .TIF)\n"
            "sem risco de travar ou perder ajustes — ou reabra uma sessão salva (.latox)."
        )
        lbl_dica_vazio.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_dica_vazio.setObjectName("MutedText")
        lay_bloco.addWidget(lbl_dica_vazio)

        linha_btns_vazio = QHBoxLayout()
        linha_btns_vazio.setSpacing(12)
        linha_btns_vazio.addStretch()

        btn_up_vazio = QPushButton("Selecionar Fotos do Computador")
        btn_up_vazio.setIcon(MinimalIcons.plus("#FFFFFF"))
        btn_up_vazio.setObjectName("PrimaryBtn")
        btn_up_vazio.setMinimumHeight(38)
        btn_up_vazio.clicked.connect(self.acao_adicionar_fotos)
        linha_btns_vazio.addWidget(btn_up_vazio)

        self.btn_abrir_vazio = QPushButton("Abrir Sessão Salva (.latox)")
        self.btn_abrir_vazio.setIcon(MinimalIcons.folder("#334155"))
        self.btn_abrir_vazio.setMinimumHeight(38)
        self.btn_abrir_vazio.clicked.connect(self.acao_abrir_sessao)
        linha_btns_vazio.addWidget(self.btn_abrir_vazio)
        linha_btns_vazio.addStretch()

        lay_bloco.addLayout(linha_btns_vazio)
        lay_drop.addWidget(self.bloco_boas_vindas, 0, Qt.AlignmentFlag.AlignCenter)
        lay_vazio.addWidget(drop_box, 1)
        self.stack_imagens.addWidget(card_vazio)

        # Estado Ativo (Inspetor de Imagem + Canvas Duplo)
        container_ativo = QWidget()
        lay_ativo = QVBoxLayout(container_ativo)
        lay_ativo.setContentsMargins(0, 0, 0, 0)
        lay_ativo.setSpacing(10)

        # Card Superior de Controles da Foto Selecionada
        card_ctrl = QFrame()
        card_ctrl.setObjectName("Win11Card")
        aplicar_sombra_card(card_ctrl)
        lay_ctrl = QVBoxLayout(card_ctrl)
        lay_ctrl.setContentsMargins(16, 12, 16, 12)
        lay_ctrl.setSpacing(10)

        # Linha 1: Nome do arquivo + Metadados rápidos sincronizados com a tabela + Badge Área
        linha_topo = QHBoxLayout()
        linha_topo.setSpacing(10)

        lbl_prefixo_arq = QLabel("Foto:")
        lbl_prefixo_arq.setObjectName("SectionLabel")
        linha_topo.addWidget(lbl_prefixo_arq)

        self.edit_nome_arquivo_atual = QLineEdit()
        self.edit_nome_arquivo_atual.setObjectName("PhotoNameEdit")
        self.edit_nome_arquivo_atual.setPlaceholderText("Nome da foto...")
        self.edit_nome_arquivo_atual.setToolTip("Clique para editar o nome desta foto")
        self.edit_nome_arquivo_atual.setMinimumWidth(140)
        self.edit_nome_arquivo_atual.editingFinished.connect(self._ao_renomear_foto_cabecalho)
        linha_topo.addWidget(self.edit_nome_arquivo_atual, 1)

        self.edit_rapido_grupo = QLineEdit()
        self.edit_rapido_grupo.setPlaceholderText("Grupo / Tratamento")
        self.edit_rapido_grupo.setFixedWidth(160)
        self.edit_rapido_grupo.editingFinished.connect(self._ao_editar_metadados_rapidos)
        linha_topo.addWidget(self.edit_rapido_grupo)

        self.edit_rapido_poco = QLineEdit()
        self.edit_rapido_poco.setPlaceholderText("Poço (ex: A1)")
        self.edit_rapido_poco.setFixedWidth(105)
        self.edit_rapido_poco.editingFinished.connect(self._ao_editar_metadados_rapidos)
        linha_topo.addWidget(self.edit_rapido_poco)

        self.edit_rapido_tempo = QLineEdit()
        self.edit_rapido_tempo.setPlaceholderText("Tempo (h)")
        self.edit_rapido_tempo.setFixedWidth(92)
        self.edit_rapido_tempo.editingFinished.connect(self._ao_editar_metadados_rapidos)
        linha_topo.addWidget(self.edit_rapido_tempo)

        self.lbl_area_atual = QLabel("Área: 0,00 µm²")
        self.lbl_area_atual.setObjectName("AreaMetricBadge")
        linha_topo.addWidget(self.lbl_area_atual)

        self.btn_analise_ok = QPushButton("Marcar OK")
        self.btn_analise_ok.setObjectName("CheckOkBtn")
        self.btn_analise_ok.setCheckable(True)
        self.btn_analise_ok.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_analise_ok.setIcon(MinimalIcons.check_circle("#475569", filled=False))
        self.btn_analise_ok.setToolTip("Confirmar que a análise desta foto está concluída e validada")
        self.btn_analise_ok.toggled.connect(self._ao_clicar_btn_analise_ok)
        linha_topo.addWidget(self.btn_analise_ok)

        lay_ctrl.addLayout(linha_topo)

        # Linha 2: Seletor de Método + Toggles Windows 11
        linha_modo = QHBoxLayout()
        linha_modo.setSpacing(8)

        lbl_met = QLabel("Método:")
        lbl_met.setObjectName("SectionLabel")
        linha_modo.addWidget(lbl_met)

        self.grupo_modo = QButtonGroup(self)
        self.grupo_modo.setExclusive(True)

        self.btn_modo_textura = QPushButton("Automático (Textura / Bordas)")
        self.btn_modo_textura.setObjectName("ModeSegBtn")
        self.btn_modo_textura.setCheckable(True)
        self.btn_modo_textura.setChecked(True)
        self.grupo_modo.addButton(self.btn_modo_textura, 0)
        linha_modo.addWidget(self.btn_modo_textura)

        self.btn_modo_intensidade = QPushButton("Automático (Intensidade)")
        self.btn_modo_intensidade.setObjectName("ModeSegBtn")
        self.btn_modo_intensidade.setCheckable(True)
        self.grupo_modo.addButton(self.btn_modo_intensidade, 1)
        linha_modo.addWidget(self.btn_modo_intensidade)

        self.btn_modo_manual = QPushButton("Desenho Manual (Polígono)")
        self.btn_modo_manual.setIcon(MinimalIcons.polygon("#334155"))
        self.btn_modo_manual.setObjectName("ModeSegBtn")
        self.btn_modo_manual.setCheckable(True)
        self.grupo_modo.addButton(self.btn_modo_manual, 2)
        linha_modo.addWidget(self.btn_modo_manual)

        self.grupo_modo.idClicked.connect(self._ao_trocar_modo_imagem)

        linha_modo.addSpacing(14)
        self.toggle_ocular = Win11ToggleSwitch("Filtro Ocular (Binóculo)", checked=True)
        self.toggle_ocular.setToolTip("Ignora automaticamente a borda circular escura da lente do microscópio.")
        self.toggle_ocular.toggled.connect(self._ao_alternar_opcoes_auto)
        linha_modo.addWidget(self.toggle_ocular)

        self.toggle_inverter = Win11ToggleSwitch("Inverter Claro/Escuro", checked=False)
        self.toggle_inverter.setVisible(False)
        self.toggle_inverter.toggled.connect(self._ao_alternar_opcoes_auto)
        linha_modo.addWidget(self.toggle_inverter)

        linha_modo.addStretch()
        lay_ctrl.addLayout(linha_modo)

        # Linha 3 (Dinâmica): Controles de Sensibilidade IA OU Barra de Desenho Manual
        self.stack_controles_modo = QStackedWidget()

        # Subpainel Automático
        self.painel_auto = QWidget()
        lay_auto = QHBoxLayout(self.painel_auto)
        lay_auto.setContentsMargins(0, 0, 0, 0)
        lay_auto.setSpacing(10)

        lbl_sens = QLabel("Ajuste Fino da IA (0 = Automático):")
        lbl_sens.setObjectName("SectionLabel")
        lay_auto.addWidget(lbl_sens)

        self.slider_sensibilidade = QSlider(Qt.Orientation.Horizontal)
        self.slider_sensibilidade.setRange(0, 255)
        self.slider_sensibilidade.setValue(0)
        self.slider_sensibilidade.valueChanged.connect(self._ao_mover_slider_sensibilidade)
        self.slider_sensibilidade.sliderReleased.connect(self._encerrar_transacao_continua)
        lay_auto.addWidget(self.slider_sensibilidade, 1)

        self.spin_sensibilidade = QSpinBox()
        self.spin_sensibilidade.setRange(0, 255)
        self.spin_sensibilidade.setValue(0)
        self.spin_sensibilidade.valueChanged.connect(self._ao_alterar_spin_sensibilidade)
        lay_auto.addWidget(self.spin_sensibilidade)

        btn_auto_zero = QPushButton("Auto (0)")
        btn_auto_zero.clicked.connect(lambda: self.slider_sensibilidade.setValue(0))
        lay_auto.addWidget(btn_auto_zero)

        self.stack_controles_modo.addWidget(self.painel_auto)

        # Subpainel Manual (Polígono)
        painel_manual = QFrame()
        painel_manual.setObjectName("SubtleBanner")
        lay_man = QHBoxLayout(painel_manual)
        lay_man.setContentsMargins(10, 6, 10, 6)
        lay_man.setSpacing(10)

        lbl_inst_man = QLabel(
            "Clique no quadro da direita para marcar os vértices da ferida. "
            "Dê duplo-clique (ou clique no 1º ponto verde) para fechar a área. Roda do mouse = Zoom."
        )
        lbl_inst_man.setObjectName("BannerText")
        lay_man.addWidget(lbl_inst_man, 1)

        self.btn_fechar_poly = QPushButton("Fechar Polígono")
        self.btn_fechar_poly.setObjectName("PrimaryBtn")
        self.btn_fechar_poly.clicked.connect(self._fechar_poligono_atual)
        lay_man.addWidget(self.btn_fechar_poly)

        self.btn_desfazer_pt = QPushButton("Desfazer Ponto")
        self.btn_desfazer_pt.clicked.connect(self._desfazer_ponto_poligono)
        lay_man.addWidget(self.btn_desfazer_pt)

        self.btn_limpar_poly = QPushButton("Limpar Desenho")
        self.btn_limpar_poly.setIcon(MinimalIcons.trash("#B91C1C"))
        self.btn_limpar_poly.setObjectName("DangerBtn")
        self.btn_limpar_poly.clicked.connect(self._limpar_poligonos_imagem)
        lay_man.addWidget(self.btn_limpar_poly)

        self.stack_controles_modo.addWidget(painel_manual)
        lay_ctrl.addWidget(self.stack_controles_modo)

        lay_ativo.addWidget(card_ctrl)

        # Card Inferior: Visualização Lado a Lado (Original | Área Identificada Interativa)
        card_vis = QFrame()
        card_vis.setObjectName("Win11Card")
        aplicar_sombra_card(card_vis)
        lay_vis = QVBoxLayout(card_vis)
        lay_vis.setContentsMargins(14, 12, 14, 12)
        lay_vis.setSpacing(8)

        grade_telas = QHBoxLayout()
        grade_telas.setSpacing(12)

        # Coluna Esquerda: Original
        col_esq = QVBoxLayout()
        col_esq.setSpacing(4)
        lbl_orig = QLabel("Imagem Original")
        lbl_orig.setObjectName("SectionLabel")
        col_esq.addWidget(lbl_orig)
        self.canvas_original = InteractiveImageCanvas(interativo_poligono=False)
        col_esq.addWidget(self.canvas_original, 1)
        grade_telas.addLayout(col_esq, 1)

        # Coluna Direita: Área Identificada / Desenho Manual
        col_dir = QVBoxLayout()
        col_dir.setSpacing(4)
        self.lbl_titulo_canvas_dir = QLabel("Área da Ferida Identificada")
        self.lbl_titulo_canvas_dir.setObjectName("SectionLabel")
        col_dir.addWidget(self.lbl_titulo_canvas_dir)
        self.canvas_resultado = InteractiveImageCanvas(interativo_poligono=True)
        self.canvas_resultado.pontoAdicionado.connect(self._adicionar_ponto_poligono)
        self.canvas_resultado.fecharPoligonoSolicitado.connect(self._fechar_poligono_atual)
        self.canvas_resultado.desfazerPontoSolicitado.connect(self._desfazer_ponto_poligono)
        col_dir.addWidget(self.canvas_resultado, 1)
        grade_telas.addLayout(col_dir, 1)

        lay_vis.addLayout(grade_telas, 1)

        # Barra de Navegação Rodapé (Foto Anterior / Próxima / OK e Próxima / Zoom / Ir para Tabela)
        barra_nav = QHBoxLayout()
        self.btn_ant_foto = QPushButton("← Foto Anterior")
        self.btn_ant_foto.clicked.connect(lambda: self._navegar_foto(-1))
        barra_nav.addWidget(self.btn_ant_foto)

        self.btn_prox_foto = QPushButton("Próxima Foto →")
        self.btn_prox_foto.clicked.connect(lambda: self._navegar_foto(1))
        barra_nav.addWidget(self.btn_prox_foto)

        self.btn_ok_e_proxima = QPushButton("OK e Próxima →")
        self.btn_ok_e_proxima.setObjectName("NextOkBtn")
        self.btn_ok_e_proxima.setIcon(MinimalIcons.check_circle("#047857", filled=False))
        self.btn_ok_e_proxima.setToolTip("Marca esta foto como Análise OK e avança automaticamente para a próxima")
        self.btn_ok_e_proxima.clicked.connect(self._acao_marcar_ok_e_avancar)
        barra_nav.addWidget(self.btn_ok_e_proxima)

        barra_nav.addSpacing(8)
        btn_reset_zoom = QPushButton("Ajustar Zoom")
        btn_reset_zoom.clicked.connect(self._ajustar_zoom_ambos)
        barra_nav.addWidget(btn_reset_zoom)

        barra_nav.addStretch()
        self.lbl_info_resolucao = QLabel("")
        self.lbl_info_resolucao.setObjectName("MutedText")
        barra_nav.addWidget(self.lbl_info_resolucao)
        barra_nav.addStretch()

        btn_ir_tabela = QPushButton("Ver Tabela Editável →")
        btn_ir_tabela.setObjectName("PrimaryBtn")
        btn_ir_tabela.clicked.connect(lambda: self._alternar_vista_principal(1))
        barra_nav.addWidget(btn_ir_tabela)

        lay_vis.addLayout(barra_nav)
        lay_ativo.addWidget(card_vis, 1)

        self.stack_imagens.addWidget(container_ativo)
        return self.stack_imagens

    # ------------------------------------------------------------------
    # PÁGINA 2: TABELA EDITÁVEL E EXPORTAÇÃO EXCEL (SEM % FECHAMENTO E SEM RESUMO)
    # ------------------------------------------------------------------
    def _criar_pagina_tabela(self) -> QWidget:
        pagina = QWidget()
        lay = QVBoxLayout(pagina)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        card_tab = QFrame()
        card_tab.setObjectName("Win11Card")
        aplicar_sombra_card(card_tab)
        lay_tab = QVBoxLayout(card_tab)
        lay_tab.setContentsMargins(16, 14, 16, 14)
        lay_tab.setSpacing(10)

        cab = QHBoxLayout()
        col_txt = QVBoxLayout()
        col_txt.setSpacing(2)
        lbl_t = QLabel("Tabela Editável de Resultados do Ensaio")
        lbl_t.setObjectName("CardTitle")
        col_txt.addWidget(lbl_t)
        lbl_sub = QLabel(
            "Dê duplo-clique para editar nomes de arquivos ou células, marque o checklist OK das análises validadas, "
            "use Ctrl+C / Ctrl+V como no Excel ou preencha várias linhas selecionadas em lote."
        )
        lbl_sub.setObjectName("MutedText")
        lbl_sub.setWordWrap(True)
        col_txt.addWidget(lbl_sub)
        cab.addLayout(col_txt, 1)

        self.btn_nova_linha = QPushButton("Nova Linha")
        self.btn_nova_linha.setIcon(MinimalIcons.plus("#1E293B"))
        self.btn_nova_linha.clicked.connect(self._acao_adicionar_linha_manual)
        cab.addWidget(self.btn_nova_linha)

        self.btn_excluir_linha = QPushButton("Excluir Linha(s)")
        self.btn_excluir_linha.setIcon(MinimalIcons.trash("#B91C1C"))
        self.btn_excluir_linha.setObjectName("DangerBtn")
        self.btn_excluir_linha.clicked.connect(self._acao_excluir_linhas_tabela)
        cab.addWidget(self.btn_excluir_linha)

        lay_tab.addLayout(cab)

        # Barra de preenchimento rápido em lote para linhas selecionadas
        barra_lote = QFrame()
        barra_lote.setObjectName("SubtleBanner")
        lay_lote = QHBoxLayout(barra_lote)
        lay_lote.setContentsMargins(10, 6, 10, 6)
        lay_lote.setSpacing(8)

        lbl_lote = QLabel("Preencher nas linhas selecionadas:")
        lbl_lote.setObjectName("SectionLabel")
        lay_lote.addWidget(lbl_lote)

        self.edit_lote_grupo = QLineEdit()
        self.edit_lote_grupo.setPlaceholderText("Grupo (ex: Controle)")
        lay_lote.addWidget(self.edit_lote_grupo)

        self.edit_lote_poco = QLineEdit()
        self.edit_lote_poco.setPlaceholderText("Poço (ex: A1)")
        self.edit_lote_poco.setMaximumWidth(120)
        lay_lote.addWidget(self.edit_lote_poco)

        self.edit_lote_tempo = QLineEdit()
        self.edit_lote_tempo.setPlaceholderText("Tempo h (ex: 0)")
        self.edit_lote_tempo.setMaximumWidth(120)
        lay_lote.addWidget(self.edit_lote_tempo)

        btn_aplicar_lote = QPushButton("Aplicar Seleção")
        btn_aplicar_lote.clicked.connect(self._acao_aplicar_lote_tabela)
        lay_lote.addWidget(btn_aplicar_lote)
        lay_lote.addStretch()

        lay_tab.addWidget(barra_lote)

        # Planilha Principal (com Checklist OK, sem % Fechamento e ocupando toda a área)
        self.tabela_resultados = SpreadsheetTableWidget(0, 8)
        self._delegate_ok_tabela = TableCheckDelegate(self.tabela_resultados)
        self.tabela_resultados.setItemDelegateForColumn(self.COL_OK, self._delegate_ok_tabela)
        self.tabela_resultados.setAlternatingRowColors(True)
        self.tabela_resultados.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.tabela_resultados.setSelectionMode(QAbstractItemView.SelectionMode.ContiguousSelection)
        self.tabela_resultados.setHorizontalHeaderLabels(
            [
                "OK",
                "Arquivo",
                "Grupo / Tratamento",
                "Poço / Réplica",
                "Tempo (h)",
                "Área da Ferida (µm²)",
                "Área (mm²)",
                "Observações",
            ]
        )
        hdr = self.tabela_resultados.horizontalHeader()
        hdr.setMinimumSectionSize(52)
        for col_i in range(7):
            hdr.setSectionResizeMode(col_i, QHeaderView.ResizeMode.Interactive)
        hdr.setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        self.tabela_resultados.setColumnWidth(0, 56)
        self.tabela_resultados.setColumnWidth(1, 185)
        self.tabela_resultados.setColumnWidth(2, 175)
        self.tabela_resultados.setColumnWidth(3, 105)
        self.tabela_resultados.setColumnWidth(4, 95)
        self.tabela_resultados.setColumnWidth(5, 160)
        self.tabela_resultados.setColumnWidth(6, 120)
        self.tabela_resultados.itemChanged.connect(self._ao_editar_celula_tabela)
        self.tabela_resultados.celulasColadas.connect(self._ao_colar_multiplas_celulas)

        lay_tab.addWidget(self.tabela_resultados, 1)

        # Botões de Exportação no Rodapé da Tabela
        rodape_exp = QHBoxLayout()
        btn_copiar_tudo = QPushButton("Copiar Tabela (Ctrl+C)")
        btn_copiar_tudo.clicked.connect(self._acao_copiar_tabela_completa)
        rodape_exp.addWidget(btn_copiar_tudo)

        rodape_exp.addStretch()

        self.container_exportar_tabela = QWidget()
        lay_exp_btns = QHBoxLayout(self.container_exportar_tabela)
        lay_exp_btns.setContentsMargins(0, 0, 0, 0)
        lay_exp_btns.setSpacing(8)

        btn_dl_csv = QPushButton("Baixar CSV (Excel PT-BR)")
        btn_dl_csv.clicked.connect(self.acao_exportar_csv)
        lay_exp_btns.addWidget(btn_dl_csv)

        btn_dl_xlsx = QPushButton("Baixar Planilha Excel (.xlsx)")
        btn_dl_xlsx.setIcon(MinimalIcons.download("#FFFFFF"))
        btn_dl_xlsx.setObjectName("PrimaryBtn")
        btn_dl_xlsx.setMinimumWidth(230)
        btn_dl_xlsx.clicked.connect(self.acao_exportar_excel)
        lay_exp_btns.addWidget(btn_dl_xlsx)

        rodape_exp.addWidget(self.container_exportar_tabela)

        lay_tab.addLayout(rodape_exp)
        lay.addWidget(card_tab, 1)
        return pagina

    def _configurar_atalhos(self) -> None:
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.acao_salvar_sessao)
        QShortcut(
            QKeySequence("Ctrl+Shift+S"),
            self,
            activated=lambda: self.acao_salvar_sessao(salvar_como=True),
        )
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self.acao_abrir_sessao)
        QShortcut(QKeySequence("Ctrl+N"), self, activated=self.acao_novo_ensaio)
        QShortcut(QKeySequence("Ctrl+E"), self, activated=self.acao_exportar_excel)
        QShortcut(QKeySequence("Ctrl+G"), self, activated=self.acao_agrupar_selecao)
        QShortcut(QKeySequence("Ctrl+Shift+G"), self, activated=self.acao_desagrupar_selecao)

    # ------------------------------------------------------------------
    # DRAG & DROP DE ARQUIVOS / PASTAS E SESSÕES (.latox)
    # ------------------------------------------------------------------
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        caminhos_imgs: List[str] = []
        for url in event.mimeData().urls():
            p = url.toLocalFile()
            if not p:
                continue
            if os.path.isfile(p):
                ext = os.path.splitext(p)[1].lower()
                if ext == ".latox":
                    if self._confirmar_descarte_se_modificado():
                        self._abrir_sessao_caminho(p)
                    return
                if ext in EXTENSOES_IMAGEM:
                    caminhos_imgs.append(p)
            elif os.path.isdir(p):
                for raiz, _, arqs in os.walk(p):
                    for arq in sorted(arqs):
                        if os.path.splitext(arq)[1].lower() in EXTENSOES_IMAGEM:
                            caminhos_imgs.append(os.path.join(raiz, arq))

        if caminhos_imgs:
            self._importar_lista_imagens(caminhos_imgs)

    # ------------------------------------------------------------------
    # HISTÓRICO DE DESFAZER (Ctrl+Z) E REFAZER (Ctrl+Y)
    # ------------------------------------------------------------------
    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Type.KeyPress and isinstance(event, QKeyEvent):
            if isinstance(watched, QWidget) and watched.window() is self:
                mods = event.modifiers()
                ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
                shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
                alt = bool(mods & Qt.KeyboardModifier.AltModifier)

                if ctrl and not alt:
                    fw = QApplication.focusWidget()
                    # Se o usuário está no meio da digitação não confirmada em uma caixa de texto,
                    # deixa o QLineEdit desfazer/refazer os caracteres digitados primeiro.
                    if not shift and event.key() == Qt.Key.Key_Z:
                        if isinstance(fw, QLineEdit) and fw.isModified() and fw.isUndoAvailable():
                            return False
                        self.acao_desfazer_undo()
                        return True
                    if (not shift and event.key() == Qt.Key.Key_Y) or (
                        shift and event.key() == Qt.Key.Key_Z
                    ):
                        if isinstance(fw, QLineEdit) and fw.isModified() and fw.isRedoAvailable():
                            return False
                        self.acao_refazer_redo()
                        return True
        return super().eventFilter(watched, event)

    def _capturar_estado_completo(self) -> dict:
        rec_ativo = self._obter_imagem_atual()
        return {
            "sessao": self.session.capturar_snapshot_memoria(),
            "id_imagem_ativa": rec_ativo.id if rec_ativo else None,
            "poligono_aberto": list(self.poligono_em_aberto),
        }

    def _aplicar_estado_completo(self, estado: dict) -> None:
        self._bloqueio_ui = True
        self.session.restaurar_snapshot_memoria(estado["sessao"])
        self.poligono_em_aberto = [
            (float(pt[0]), float(pt[1])) for pt in estado.get("poligono_aberto", [])
        ]
        id_alvo = estado.get("id_imagem_ativa")
        if id_alvo:
            self.indice_imagem_atual = next(
                (i for i, im in enumerate(self.session.imagens) if im.id == id_alvo),
                0 if self.session.imagens else -1,
            )
        else:
            self.indice_imagem_atual = 0 if self.session.imagens else -1
        self._bloqueio_ui = False

        self._sincronizar_toda_ui_da_sessao()
        self._timer_autosave.start()

    def _atualizar_botoes_historico(self) -> None:
        if hasattr(self, "btn_undo"):
            self.btn_undo.setEnabled(bool(self._pilha_undo))
        if hasattr(self, "btn_redo"):
            self.btn_redo.setEnabled(bool(self._pilha_redo))

    def _reiniciar_historico_undo(self) -> None:
        self._timer_fim_continuo.stop()
        self._em_transacao_continua = False
        self._pilha_undo.clear()
        self._pilha_redo.clear()
        self._estado_confirmado = self._capturar_estado_completo()
        self._atualizar_botoes_historico()

    def _encerrar_transacao_continua(self) -> None:
        if self._em_transacao_continua:
            self._timer_fim_continuo.stop()
            self._em_transacao_continua = False
            self._estado_confirmado = self._capturar_estado_completo()
            self._atualizar_botoes_historico()

    def _registrar_alteracao_historico(self, continuo: bool = False) -> None:
        novo_estado = self._capturar_estado_completo()
        if not self._estado_confirmado:
            self._estado_confirmado = novo_estado
            return

        mudou = (
            novo_estado["sessao"] != self._estado_confirmado.get("sessao")
            or novo_estado["poligono_aberto"] != self._estado_confirmado.get("poligono_aberto")
        )
        if not mudou:
            return

        if continuo:
            if not self._em_transacao_continua:
                self._pilha_undo.append(self._estado_confirmado)
                if len(self._pilha_undo) > self.MAX_HISTORICO_UNDO:
                    self._pilha_undo.pop(0)
                self._pilha_redo.clear()
                self._em_transacao_continua = True
            self._estado_confirmado = novo_estado
            self._timer_fim_continuo.start()
        else:
            if self._em_transacao_continua:
                self._encerrar_transacao_continua()
            self._pilha_undo.append(self._estado_confirmado)
            if len(self._pilha_undo) > self.MAX_HISTORICO_UNDO:
                self._pilha_undo.pop(0)
            self._pilha_redo.clear()
            self._estado_confirmado = novo_estado

        self._atualizar_botoes_historico()

    def acao_desfazer_undo(self) -> None:
        self._encerrar_transacao_continua()
        if not self._pilha_undo:
            return
        self._pilha_redo.append(self._estado_confirmado)
        estado_ant = self._pilha_undo.pop()
        self._estado_confirmado = estado_ant
        self._aplicar_estado_completo(estado_ant)
        self._atualizar_botoes_historico()

    def acao_refazer_redo(self) -> None:
        self._encerrar_transacao_continua()
        if not self._pilha_redo:
            return
        self._pilha_undo.append(self._estado_confirmado)
        estado_prox = self._pilha_redo.pop()
        self._estado_confirmado = estado_prox
        self._aplicar_estado_completo(estado_prox)
        self._atualizar_botoes_historico()

    # ------------------------------------------------------------------
    # FLUXO DE SESSÃO (.latox), AUTOSAVE E IMPORTAÇÃO DE FOTOS
    # ------------------------------------------------------------------
    def _marcar_modificado(self, continuo: bool = False) -> None:
        self._registrar_alteracao_historico(continuo=continuo)
        self.session.modificado = True
        self._atualizar_indicador_sessao()
        self._timer_autosave.start()

    def _atualizar_indicador_sessao(self) -> None:
        nome_arq = (
            os.path.basename(self.session.arquivo_sessao_atual)
            if self.session.arquivo_sessao_atual
            else ""
        )
        if self.session.modificado:
            texto = f"Alterado ({nome_arq})" if nome_arq else "Não salvo"
            self.lbl_status_sessao.setText(texto)
            self.lbl_status_sessao.setObjectName("StatusBadgeDirty")
        else:
            texto = f"Salvo ({nome_arq})" if nome_arq else "Sessão Pronta"
            self.lbl_status_sessao.setText(texto)
            self.lbl_status_sessao.setObjectName("StatusBadgeSaved")
        self.lbl_status_sessao.style().unpolish(self.lbl_status_sessao)
        self.lbl_status_sessao.style().polish(self.lbl_status_sessao)

    def _verificar_recuperacao_autosave(self) -> None:
        dados = AssaySession.existe_autosave_recuperavel()
        if not dados:
            return
        qtd = len(dados.get("imagens", []))
        titulo = dados.get("titulo_ensaio", "Ensaio")
        resp = QMessageBox.question(
            self,
            "Recuperação Automática de Sessão",
            f"Encontramos uma sessão anterior não salva:\n\n"
            f"• Projeto: {titulo}\n"
            f"• Fotos carregadas: {qtd}\n\n"
            f"Deseja restaurar todo o progresso automaticamente?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if resp == QMessageBox.StandardButton.Yes:
            self.session.restaurar_de_autosave(dados)
            self.indice_imagem_atual = 0 if self.session.imagens else -1
            self._sincronizar_toda_ui_da_sessao()
            self._reiniciar_historico_undo()
        else:
            AssaySession.limpar_autosave()

    def _confirmar_descarte_se_modificado(self) -> bool:
        if not self.session.modificado:
            return True
        msg = QMessageBox(self)
        msg.setWindowTitle("Salvar Sessão?")
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setText("Existem alterações não salvas no ensaio atual.")
        msg.setInformativeText("Deseja salvar a sessão (.latox) antes de continuar?")
        btn_s = msg.addButton("Salvar Sessão", QMessageBox.ButtonRole.AcceptRole)
        btn_n = msg.addButton("Não Salvar", QMessageBox.ButtonRole.DestructiveRole)
        msg.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        msg.exec()

        clicado = msg.clickedButton()
        if clicado == btn_s:
            return self.acao_salvar_sessao()
        if clicado == btn_n:
            return True
        return False

    def acao_novo_ensaio(self) -> None:
        if not self._confirmar_descarte_se_modificado():
            return
        self.session.limpar_novo_ensaio()
        self.session.limpar_autosave()
        self.indice_imagem_atual = -1
        self.poligono_em_aberto.clear()
        self._sincronizar_toda_ui_da_sessao()
        self._reiniciar_historico_undo()

    def acao_abrir_sessao(self) -> None:
        if not self._confirmar_descarte_se_modificado():
            return
        caminho, _ = QFileDialog.getOpenFileName(
            self,
            "Abrir Sessão LATOX WoundHeal",
            "",
            "Sessão LATOX (*.latox);;Todos os Arquivos (*.*)",
        )
        if caminho:
            self._abrir_sessao_caminho(caminho)

    def _abrir_sessao_caminho(self, caminho: str) -> None:
        try:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            self.session.carregar_sessao_latox(caminho)
            self.indice_imagem_atual = 0 if self.session.imagens else -1
            self.poligono_em_aberto.clear()
            self._sincronizar_toda_ui_da_sessao()
            self._reiniciar_historico_undo()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Erro ao Abrir Sessão",
                f"Não foi possível carregar o arquivo de sessão:\n{exc}",
            )
        finally:
            QApplication.restoreOverrideCursor()

    def acao_salvar_sessao(self, salvar_como: bool = False) -> bool:
        caminho = self.session.arquivo_sessao_atual
        if salvar_como or not caminho:
            sugestao = f"{self.session.titulo_ensaio.strip() or 'ensaio_latox'}.latox"
            caminho, _ = QFileDialog.getSaveFileName(
                self,
                "Salvar Sessão LATOX WoundHeal",
                sugestao,
                "Sessão LATOX (*.latox)",
            )
            if not caminho:
                return False
            if not caminho.lower().endswith(".latox"):
                caminho += ".latox"

        try:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            self.session.salvar_sessao_latox(caminho)
            self._atualizar_indicador_sessao()
            return True
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Erro ao Salvar Sessão",
                f"Falha ao salvar o pacote de sessão .latox:\n{exc}",
            )
            return False
        finally:
            QApplication.restoreOverrideCursor()

    def acao_adicionar_fotos(self, folder_id_alvo: Optional[str] = None) -> None:
        if not isinstance(folder_id_alvo, str):
            folder_id_alvo = self._obter_pasta_contexto_atual()
        arquivos, _ = QFileDialog.getOpenFileNames(
            self,
            "Selecionar Fotos do Ensaio (Ordem Cronológica / Múltiplos Poços)",
            "",
            "Imagens (*.png *.jpg *.jpeg *.tif *.tiff *.bmp)",
        )
        if arquivos:
            self._importar_lista_imagens(arquivos, folder_id=folder_id_alvo)

    def acao_adicionar_pasta(self) -> None:
        pasta = QFileDialog.getExistingDirectory(
            self, "Selecionar Pasta com Imagens do Ensaio"
        )
        if not pasta:
            return
        caminhos = [
            os.path.join(pasta, f)
            for f in sorted(os.listdir(pasta))
            if os.path.splitext(f)[1].lower() in EXTENSOES_IMAGEM
        ]
        if not caminhos:
            QMessageBox.information(
                self, "Nenhuma Imagem", "Nenhuma imagem compatível encontrada na pasta escolhida."
            )
            return
        # Cria automaticamente um grupo com o nome da pasta importada!
        nome_grupo = os.path.basename(os.path.normpath(pasta)) or "Pasta Importada"
        novo_grupo = self.session.criar_pasta(nome=nome_grupo)
        self._importar_lista_imagens(caminhos, folder_id=novo_grupo.id)

    def _importar_lista_imagens(
        self, caminhos: List[str], folder_id: Optional[str] = None
    ) -> None:
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            novas = self.session.adicionar_imagens(caminhos, folder_id=folder_id)
        except Exception as exc:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(
                self, "Aviso na Importação", f"Algumas imagens não puderam ser lidas:\n{exc}"
            )
            return
        finally:
            QApplication.restoreOverrideCursor()

        if novas:
            self.indice_imagem_atual = self.session.imagens.index(novas[0])
            self._reconstruir_lista_lateral()
            self._atualizar_estado_interface()
            self._recarregar_imagem_ativa(preservar_zoom=False)
            self._atualizar_tabelas_interface()
            self._marcar_modificado()

    def _ao_soltar_arquivos_na_arvore(
        self, caminhos: List[str], folder_id_alvo: Optional[str]
    ) -> None:
        fid = str(folder_id_alvo) if folder_id_alvo else None
        self._importar_lista_imagens(caminhos, folder_id=fid)

    def _obter_pasta_contexto_atual(self) -> Optional[str]:
        """Se o usuário estiver com uma pasta selecionada na árvore, retorna o ID dela."""
        selecionados = self.arvore_imagens.selectedItems()
        if len(selecionados) == 1 and selecionados[0].data(0, ROLE_TIPO_ARVORE) == "pasta":
            return str(selecionados[0].data(0, ROLE_ID_ARVORE))
        return None

    # ------------------------------------------------------------------
    # AGRUPAMENTO ESTILO PHOTOSHOP E RENOMEAÇÃO POR DUPLO-CLIQUE
    # ------------------------------------------------------------------
    def acao_criar_pasta_vazia(self) -> None:
        parent_id = self._obter_pasta_contexto_atual()
        nova = self.session.criar_pasta(parent_id=parent_id)
        self.session.reordenar_pela_hierarquia()
        self._reconstruir_lista_lateral()
        self._atualizar_estado_interface()
        self._marcar_modificado()
        self._iniciar_edicao_item_por_id("pasta", nova.id)

    def acao_agrupar_selecao(self) -> None:
        selecionados = self.arvore_imagens.selectedItems()
        ids_imgs: List[str] = []
        ids_pastas: List[str] = []
        for it in selecionados:
            tipo = it.data(0, ROLE_TIPO_ARVORE)
            id_item = str(it.data(0, ROLE_ID_ARVORE))
            if tipo == "imagem":
                ids_imgs.append(id_item)
            elif tipo == "pasta":
                ids_pastas.append(id_item)

        if not ids_imgs and not ids_pastas:
            # Se nada estiver selecionado, cria um novo grupo vazio pronto para renomear
            self.acao_criar_pasta_vazia()
            return

        rec_ativo = self._obter_imagem_atual()
        id_ativo = rec_ativo.id if rec_ativo else None

        nova_pasta = self.session.agrupar_selecao_em_pasta(ids_imgs, ids_pastas)
        if id_ativo:
            novo_idx = next(
                (i for i, im in enumerate(self.session.imagens) if im.id == id_ativo), -1
            )
            if novo_idx >= 0:
                self.indice_imagem_atual = novo_idx

        self._reconstruir_lista_lateral()
        self._atualizar_tabelas_interface()
        self._marcar_modificado()
        self._iniciar_edicao_item_por_id("pasta", nova_pasta.id)

    def acao_desagrupar_selecao(self) -> None:
        selecionados = self.arvore_imagens.selectedItems()
        pastas_sel = [
            str(it.data(0, ROLE_ID_ARVORE))
            for it in selecionados
            if it.data(0, ROLE_TIPO_ARVORE) == "pasta"
        ]
        if not pastas_sel:
            # Se o usuário selecionou uma foto que está dentro de uma pasta, oferece desagrupar a pasta pai
            if len(selecionados) == 1 and selecionados[0].parent() is not None:
                pai = selecionados[0].parent()
                if pai.data(0, ROLE_TIPO_ARVORE) == "pasta":
                    pastas_sel.append(str(pai.data(0, ROLE_ID_ARVORE)))
        if not pastas_sel:
            return

        rec_ativo = self._obter_imagem_atual()
        id_ativo = rec_ativo.id if rec_ativo else None

        for fid in pastas_sel:
            self.session.desagrupar_pasta(fid)

        if id_ativo:
            self.indice_imagem_atual = next(
                (i for i, im in enumerate(self.session.imagens) if im.id == id_ativo), 0
            )

        self._reconstruir_lista_lateral()
        self._atualizar_tabelas_interface()
        self._marcar_modificado()

    def acao_remover_selecao_arvore(self) -> None:
        selecionados = self.arvore_imagens.selectedItems()
        if not selecionados:
            rec = self._obter_imagem_atual()
            if not rec:
                return
            self.session.remover_imagem(rec.id)
        else:
            ids_pastas = [
                str(it.data(0, ROLE_ID_ARVORE))
                for it in selecionados
                if it.data(0, ROLE_TIPO_ARVORE) == "pasta"
            ]
            ids_imgs = [
                str(it.data(0, ROLE_ID_ARVORE))
                for it in selecionados
                if it.data(0, ROLE_TIPO_ARVORE) == "imagem"
            ]
            if ids_pastas:
                total_fotos_pastas = sum(
                    self.session.contar_imagens_na_pasta(fid) for fid in ids_pastas
                )
                if total_fotos_pastas > 0:
                    msg = QMessageBox(self)
                    msg.setWindowTitle("Remover Grupo")
                    msg.setIcon(QMessageBox.Icon.Question)
                    msg.setText("O grupo selecionado contém fotos.")
                    msg.setInformativeText(
                        "Deseja apenas desfazer o grupo (mantendo as fotos) ou excluir o grupo e todas as fotos dentro dele?"
                    )
                    btn_desag = msg.addButton(
                        "Apenas Desagrupar (Manter Fotos)", QMessageBox.ButtonRole.AcceptRole
                    )
                    btn_tudo = msg.addButton(
                        "Excluir Grupo e Fotos", QMessageBox.ButtonRole.DestructiveRole
                    )
                    msg.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
                    msg.exec()
                    clicado = msg.clickedButton()
                    if clicado == btn_desag:
                        for fid in ids_pastas:
                            self.session.desagrupar_pasta(fid)
                    elif clicado == btn_tudo:
                        for fid in ids_pastas:
                            self.session.remover_pasta_e_conteudo(fid)
                    else:
                        return
                else:
                    for fid in ids_pastas:
                        self.session.remover_pasta_e_conteudo(fid)

            for im_id in ids_imgs:
                self.session.remover_imagem(im_id)

        self.poligono_em_aberto.clear()
        if not self.session.imagens:
            self.indice_imagem_atual = -1
        else:
            self.indice_imagem_atual = min(
                max(0, self.indice_imagem_atual), len(self.session.imagens) - 1
            )
        self._reconstruir_lista_lateral()
        self._atualizar_estado_interface()
        self._recarregar_imagem_ativa(preservar_zoom=False)
        self._atualizar_tabelas_interface()
        self._marcar_modificado()

    def _iniciar_edicao_item_por_id(self, tipo: str, id_alvo: str) -> None:
        it = self._encontrar_item_arvore(tipo, id_alvo)
        if it is not None:
            self.arvore_imagens.setCurrentItem(it)
            self.arvore_imagens.scrollToItem(it)
            QTimer.singleShot(20, lambda: self.arvore_imagens.editItem(it, 0))

    def _encontrar_item_arvore(
        self, tipo: str, id_alvo: str, raiz: Optional[QTreeWidgetItem] = None
    ) -> Optional[QTreeWidgetItem]:
        pai = raiz if raiz is not None else self.arvore_imagens.invisibleRootItem()
        for i in range(pai.childCount()):
            filho = pai.child(i)
            if (
                filho.data(0, ROLE_TIPO_ARVORE) == tipo
                and str(filho.data(0, ROLE_ID_ARVORE)) == id_alvo
            ):
                return filho
            achado = self._encontrar_item_arvore(tipo, id_alvo, filho)
            if achado is not None:
                return achado
        return None

    def _abrir_menu_contexto_arvore(self, pos: QPoint) -> None:
        item = self.arvore_imagens.itemAt(pos)
        menu = QMenu(self)
        cor_ic = "#E2E8F0" if self.tema_escuro else "#1E293B"
        cor_suave = "#CBD5E1" if self.tema_escuro else "#334155"
        cor_ok = "#34D399" if self.tema_escuro else "#059669"
        cor_perigo = "#FCA5A5" if self.tema_escuro else "#B91C1C"

        if item is None:
            ac_novo_g = menu.addAction(MinimalIcons.folder(cor_ic, plus_sign=True), "Criar Novo Grupo")
            ac_add_f = menu.addAction(MinimalIcons.plus(cor_ic), "Adicionar Fotos...")
            escolhido = menu.exec(self.arvore_imagens.viewport().mapToGlobal(pos))
            if escolhido == ac_novo_g:
                self.acao_criar_pasta_vazia()
            elif escolhido == ac_add_f:
                self.acao_adicionar_fotos()
            return

        tipo = item.data(0, ROLE_TIPO_ARVORE)
        id_item = str(item.data(0, ROLE_ID_ARVORE))

        if tipo == "pasta":
            ac_ren = menu.addAction(MinimalIcons.edit(cor_suave), "Renomear Grupo (Duplo-clique)")
            ac_add_aqui = menu.addAction(MinimalIcons.plus(cor_ic), "Adicionar Fotos neste Grupo...")
            ac_marcar_todas_ok = menu.addAction(
                MinimalIcons.check_circle(cor_ok), "Marcar todas do grupo como Análise OK"
            )
            menu.addSeparator()
            ac_aplicar_grupo = menu.addAction(
                MinimalIcons.tag(cor_suave),
                'Definir nome da pasta como "Grupo / Tratamento" das fotos',
            )
            ac_aplicar_poco = menu.addAction(
                MinimalIcons.tag(cor_suave),
                'Definir nome da pasta como "Poço / Réplica" das fotos',
            )
            menu.addSeparator()
            ac_desag = menu.addAction(
                MinimalIcons.ungroup(cor_suave), "Desagrupar (Manter Fotos)  [Ctrl+Shift+G]"
            )
            ac_exc = menu.addAction(MinimalIcons.trash(cor_perigo), "Excluir Grupo...")

            escolhido = menu.exec(self.arvore_imagens.viewport().mapToGlobal(pos))
            if escolhido == ac_ren:
                self.arvore_imagens.editItem(item, 0)
            elif escolhido == ac_add_aqui:
                self.acao_adicionar_fotos(folder_id_alvo=id_item)
            elif escolhido == ac_marcar_todas_ok:
                ids_sub = set(self.session.obter_subpastas_recursivas(id_item))
                for im in self.session.imagens:
                    if im.folder_id in ids_sub:
                        im.analise_ok = True
                self._reconstruir_lista_lateral()
                self._recarregar_imagem_ativa(preservar_zoom=True)
                self._atualizar_tabelas_interface()
                self._marcar_modificado()
            elif escolhido == ac_aplicar_grupo:
                self._aplicar_nome_pasta_nos_metadados(id_item, campo="grupo")
            elif escolhido == ac_aplicar_poco:
                self._aplicar_nome_pasta_nos_metadados(id_item, campo="poco")
            elif escolhido == ac_desag:
                self.session.desagrupar_pasta(id_item)
                self._reconstruir_lista_lateral()
                self._atualizar_tabelas_interface()
                self._marcar_modificado()
            elif escolhido == ac_exc:
                self.arvore_imagens.setCurrentItem(item)
                self.acao_remover_selecao_arvore()
        else:
            rec_ctx = next((im for im in self.session.imagens if im.id == id_item), None)
            txt_chk = "Desmarcar Análise OK" if (rec_ctx and rec_ctx.analise_ok) else "Marcar Análise OK"
            ac_chk = menu.addAction(MinimalIcons.check_circle(cor_ok), txt_chk)
            ac_ren = menu.addAction(MinimalIcons.edit(cor_suave), "Renomear Foto (Duplo-clique)")
            ac_agr = menu.addAction(
                MinimalIcons.folder(cor_ic), "Agrupar Seleção em Nova Pasta  [Ctrl+G]"
            )
            ac_tirar = None
            if item.parent() is not None:
                ac_tirar = menu.addAction(MinimalIcons.ungroup(cor_suave), "Tirar Foto de Dentro do Grupo")
            menu.addSeparator()
            ac_rem = menu.addAction(MinimalIcons.trash(cor_perigo), "Remover Foto(s) Selecionada(s)")

            escolhido = menu.exec(self.arvore_imagens.viewport().mapToGlobal(pos))
            if escolhido == ac_chk:
                self._ao_alternar_checklist_por_id(id_item)
            elif escolhido == ac_ren:
                self.arvore_imagens.editItem(item, 0)
            elif escolhido == ac_agr:
                self.acao_agrupar_selecao()
            elif ac_tirar is not None and escolhido == ac_tirar:
                if rec_ctx:
                    rec_ctx.folder_id = None
                    rec_ctx.posicao = self.session._proxima_posicao_filho(None)
                    self.session.reordenar_pela_hierarquia()
                    self.indice_imagem_atual = self.session.imagens.index(rec_ctx)
                    self._reconstruir_lista_lateral()
                    self._atualizar_tabelas_interface()
                    self._marcar_modificado()
            elif escolhido == ac_rem:
                self.acao_remover_selecao_arvore()

    def _aplicar_nome_pasta_nos_metadados(self, folder_id: str, campo: str) -> None:
        pasta = next((p for p in self.session.pastas if p.id == folder_id), None)
        if not pasta:
            return
        ids_sub = set(self.session.obter_subpastas_recursivas(folder_id))
        for im in self.session.imagens:
            if im.folder_id in ids_sub:
                if campo == "grupo":
                    im.grupo = pasta.nome
                elif campo == "poco":
                    im.poco = pasta.nome
        self._reconstruir_lista_lateral()
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._atualizar_tabelas_interface()
        self._marcar_modificado()

    def _sincronizar_modelo_pela_arvore(self) -> None:
        """Lê a estrutura visual após Drag & Drop na árvore e atualiza pastas/ordem das fotos."""
        if self._bloqueio_ui or self.edit_busca_fotos.text().strip():
            return

        rec_ativo = self._obter_imagem_atual()
        id_ativo = rec_ativo.id if rec_ativo else None

        mapa_pastas = {p.id: p for p in self.session.pastas}
        mapa_imgs = {im.id: im for im in self.session.imagens}

        def ler_no(no_pai: QTreeWidgetItem, id_pasta_pai: Optional[str]) -> None:
            for pos in range(no_pai.childCount()):
                filho = no_pai.child(pos)
                tipo = filho.data(0, ROLE_TIPO_ARVORE)
                id_obj = str(filho.data(0, ROLE_ID_ARVORE))
                if tipo == "pasta" and id_obj in mapa_pastas:
                    p_obj = mapa_pastas[id_obj]
                    p_obj.parent_id = id_pasta_pai
                    p_obj.posicao = pos
                    p_obj.expandido = filho.isExpanded()
                    ler_no(filho, p_obj.id)
                elif tipo == "imagem" and id_obj in mapa_imgs:
                    im_obj = mapa_imgs[id_obj]
                    im_obj.folder_id = id_pasta_pai
                    im_obj.posicao = pos

        ler_no(self.arvore_imagens.invisibleRootItem(), None)
        self.session.reordenar_pela_hierarquia()

        if id_ativo:
            self.indice_imagem_atual = next(
                (i for i, im in enumerate(self.session.imagens) if im.id == id_ativo), 0
            )

        self._reconstruir_lista_lateral()
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._atualizar_tabelas_interface()
        self._marcar_modificado()

    def _ao_renomear_item_arvore(self, item: QTreeWidgetItem, col: int) -> None:
        if self._bloqueio_ui or col != 0:
            return
        novo_nome = item.text(0).strip()
        tipo = item.data(0, ROLE_TIPO_ARVORE)
        id_obj = str(item.data(0, ROLE_ID_ARVORE))

        if tipo == "pasta":
            aplicado = self.session.renomear_pasta(id_obj, novo_nome)
            if not aplicado:
                self._reconstruir_lista_lateral()
                return
            self._marcar_modificado()
        elif tipo == "imagem":
            aplicado = self.session.renomear_imagem(id_obj, novo_nome)
            if not aplicado:
                self._reconstruir_lista_lateral()
                return
            self._recarregar_imagem_ativa(preservar_zoom=True)
            self._atualizar_tabelas_interface()
            self._marcar_modificado()

    def _ao_alternar_expansao_pasta(self, item: QTreeWidgetItem) -> None:
        if self._bloqueio_ui:
            return
        if item.data(0, ROLE_TIPO_ARVORE) == "pasta":
            fid = str(item.data(0, ROLE_ID_ARVORE))
            pasta = next((p for p in self.session.pastas if p.id == fid), None)
            if pasta:
                pasta.expandido = item.isExpanded()

    # ------------------------------------------------------------------
    # SINCRONIZAÇÃO DE INTERFACE E PROCESSAMENTO EM TEMPO REAL
    # ------------------------------------------------------------------
    def _obter_imagem_atual(self) -> Optional[ImageRecord]:
        if 0 <= self.indice_imagem_atual < len(self.session.imagens):
            return self.session.imagens[self.indice_imagem_atual]
        return None

    def _sincronizar_toda_ui_da_sessao(self) -> None:
        self._bloqueio_ui = True
        self.edit_titulo_projeto.setText(self.session.titulo_ensaio)
        self.edit_titulo_projeto.setCursorPosition(0)
        self.spin_escala.setValue(self.session.escala_px_por_um)
        self._bloqueio_ui = False

        self._reconstruir_lista_lateral()
        self._atualizar_estado_interface()
        self._recarregar_imagem_ativa(preservar_zoom=False)
        self._atualizar_tabelas_interface()
        self._atualizar_indicador_sessao()

    def _alternar_vista_principal(self, id_vista: int) -> None:
        self.btn_vista_imagens.setChecked(id_vista == 0)
        self.btn_vista_tabela.setChecked(id_vista == 1)
        self.stack_principal.setCurrentIndex(id_vista)
        self._atualizar_icones_tema()
        if id_vista == 1:
            self._atualizar_tabelas_interface()

    def _formatar_subtitulo_foto(self, rec: ImageRecord) -> str:
        area_fmt = f"{rec.area_final_um2:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        partes_meta = [
            p
            for p in (
                rec.grupo,
                rec.poco,
                f"{rec.tempo_h:g}h" if rec.tempo_h is not None else "",
            )
            if p
        ]
        sub_meta = f" • {' | '.join(partes_meta)}" if partes_meta else ""
        return f"{area_fmt} µm²{sub_meta}"

    def _atualizar_cabecalho_contagem_fotos(self) -> None:
        n_fotos = len(self.session.imagens)
        n_ok = sum(1 for im in self.session.imagens if im.analise_ok)
        if n_fotos > 0:
            self.lbl_contagem_fotos.setText(f"FOTOS ({n_fotos}) • {n_ok}/{n_fotos} OK")
        else:
            self.lbl_contagem_fotos.setText("FOTOS (0)")

    def _reconstruir_lista_lateral(self) -> None:
        filtro = self.edit_busca_fotos.text().strip().lower()
        self._bloqueio_ui = True
        self.arvore_imagens.blockSignals(True)
        self.arvore_imagens.clear()
        self.arvore_imagens.setDragEnabled(not bool(filtro))

        mapa_idx_img = {rec.id: idx + 1 for idx, rec in enumerate(self.session.imagens)}
        rec_ativo = self._obter_imagem_atual()
        id_ativo = rec_ativo.id if rec_ativo else None
        item_para_selecionar: Optional[QTreeWidgetItem] = None

        def imagem_bate_filtro(rec: ImageRecord, nomes_pastas_ancestrais: str) -> bool:
            if not filtro:
                return True
            alvo = f"{rec.filename} {rec.grupo} {rec.poco} {rec.observacoes} {nomes_pastas_ancestrais}".lower()
            return filtro in alvo

        def popular_nivel(
            parent_id: Optional[str],
            container_pai: QTreeWidgetItem,
            ancestrais_txt: str = "",
        ) -> int:
            adicionados = 0
            nonlocal item_para_selecionar
            for tipo, obj in self.session.obter_filhos_ordenados(parent_id):
                if tipo == "pasta":
                    pasta: PhotoFolder = obj  # type: ignore[assignment]
                    item_p = QTreeWidgetItem()
                    item_p.setText(0, pasta.nome)
                    item_p.setData(0, ROLE_TIPO_ARVORE, "pasta")
                    item_p.setData(0, ROLE_ID_ARVORE, pasta.id)
                    qtd_ok, qtd_tot = self.session.contar_progresso_na_pasta(pasta.id)
                    badge_txt = f"{qtd_ok}/{qtd_tot} OK" if qtd_tot > 0 else "0 fotos"
                    item_p.setData(0, ROLE_SUBTITULO_ARVORE, badge_txt)
                    item_p.setData(
                        0, ROLE_PASTA_COMPLETA_ARVORE, bool(qtd_tot > 0 and qtd_ok == qtd_tot)
                    )
                    item_p.setFlags(
                        Qt.ItemFlag.ItemIsSelectable
                        | Qt.ItemFlag.ItemIsEnabled
                        | Qt.ItemFlag.ItemIsEditable
                        | Qt.ItemFlag.ItemIsDragEnabled
                        | Qt.ItemFlag.ItemIsDropEnabled
                    )
                    novo_anc = f"{ancestrais_txt} {pasta.nome}".strip()
                    container_pai.addChild(item_p)
                    filhos_visiveis = popular_nivel(pasta.id, item_p, novo_anc)
                    if filtro and filhos_visiveis == 0 and filtro not in pasta.nome.lower():
                        container_pai.removeChild(item_p)
                    else:
                        item_p.setExpanded(True if filtro else pasta.expandido)
                        adicionados += 1
                else:
                    rec: ImageRecord = obj  # type: ignore[assignment]
                    if not imagem_bate_filtro(rec, ancestrais_txt):
                        continue
                    item_i = QTreeWidgetItem()
                    item_i.setText(0, rec.filename)
                    item_i.setData(0, ROLE_TIPO_ARVORE, "imagem")
                    item_i.setData(0, ROLE_ID_ARVORE, rec.id)
                    item_i.setData(0, ROLE_NUM_ARVORE, mapa_idx_img.get(rec.id, 0))
                    item_i.setData(0, ROLE_OK_ARVORE, bool(rec.analise_ok))
                    item_i.setData(0, ROLE_MODO_ARVORE, rec.modo)
                    item_i.setData(0, ROLE_SUBTITULO_ARVORE, self._formatar_subtitulo_foto(rec))
                    item_i.setFlags(
                        Qt.ItemFlag.ItemIsSelectable
                        | Qt.ItemFlag.ItemIsEnabled
                        | Qt.ItemFlag.ItemIsEditable
                        | Qt.ItemFlag.ItemIsDragEnabled
                    )
                    container_pai.addChild(item_i)
                    adicionados += 1
                    if rec.id == id_ativo:
                        item_para_selecionar = item_i
            return adicionados

        popular_nivel(None, self.arvore_imagens.invisibleRootItem())

        if item_para_selecionar is not None:
            self.arvore_imagens.setCurrentItem(item_para_selecionar)

        self.arvore_imagens.blockSignals(False)
        self._bloqueio_ui = False
        self._atualizar_cabecalho_contagem_fotos()

    def _atualizar_badges_pastas_na_arvore(self, raiz: Optional[QTreeWidgetItem] = None) -> None:
        pai = raiz if raiz is not None else self.arvore_imagens.invisibleRootItem()
        for i in range(pai.childCount()):
            filho = pai.child(i)
            if filho.data(0, ROLE_TIPO_ARVORE) == "pasta":
                fid = str(filho.data(0, ROLE_ID_ARVORE))
                qtd_ok, qtd_tot = self.session.contar_progresso_na_pasta(fid)
                filho.setData(
                    0, ROLE_SUBTITULO_ARVORE, f"{qtd_ok}/{qtd_tot} OK" if qtd_tot > 0 else "0 fotos"
                )
                filho.setData(
                    0, ROLE_PASTA_COMPLETA_ARVORE, bool(qtd_tot > 0 and qtd_ok == qtd_tot)
                )
                self._atualizar_badges_pastas_na_arvore(filho)

    def _atualizar_item_atual_na_lista(self) -> None:
        rec = self._obter_imagem_atual()
        if not rec:
            return
        it = self._encontrar_item_arvore("imagem", rec.id)
        if it is not None:
            self._bloqueio_ui = True
            self.arvore_imagens.blockSignals(True)
            it.setText(0, rec.filename)
            it.setData(0, ROLE_OK_ARVORE, bool(rec.analise_ok))
            it.setData(0, ROLE_MODO_ARVORE, rec.modo)
            it.setData(0, ROLE_SUBTITULO_ARVORE, self._formatar_subtitulo_foto(rec))
            self._atualizar_badges_pastas_na_arvore()
            self.arvore_imagens.blockSignals(False)
            self._bloqueio_ui = False
            self._atualizar_cabecalho_contagem_fotos()
            self.arvore_imagens.viewport().update()

    def _filtrar_lista_imagens(self) -> None:
        self._reconstruir_lista_lateral()

    def _ao_mudar_selecao_arvore(self) -> None:
        if self._bloqueio_ui:
            return
        selecionados = self.arvore_imagens.selectedItems()
        self._atualizar_estado_interface()
        if not selecionados:
            return
        # Foca a primeira foto selecionada (ou o item atual se for foto)
        atual = self.arvore_imagens.currentItem()
        candidato = (
            atual
            if (atual in selecionados and atual.data(0, ROLE_TIPO_ARVORE) == "imagem")
            else next(
                (it for it in selecionados if it.data(0, ROLE_TIPO_ARVORE) == "imagem"),
                None,
            )
        )
        if candidato is None:
            return
        id_img = str(candidato.data(0, ROLE_ID_ARVORE))
        idx_real = next(
            (i for i, im in enumerate(self.session.imagens) if im.id == id_img), -1
        )
        if idx_real >= 0 and idx_real != self.indice_imagem_atual:
            self.indice_imagem_atual = idx_real
            self.poligono_em_aberto.clear()
            self._recarregar_imagem_ativa(preservar_zoom=False)
            if self.stack_principal.currentIndex() != 0:
                self._alternar_vista_principal(0)

    def _navegar_foto(self, passo: int) -> None:
        novo = self.indice_imagem_atual + passo
        if 0 <= novo < len(self.session.imagens):
            self.indice_imagem_atual = novo
            self.poligono_em_aberto.clear()
            self._reconstruir_lista_lateral()
            self._recarregar_imagem_ativa(preservar_zoom=False)

    def _atualizar_visual_botao_ok(self, marcado: bool) -> None:
        self.btn_analise_ok.setChecked(marcado)
        if marcado:
            self.btn_analise_ok.setText("Análise OK")
            self.btn_analise_ok.setIcon(MinimalIcons.check_circle("#FFFFFF", filled=False))
        else:
            cor_inativo = "#CBD5E1" if self.tema_escuro else "#475569"
            self.btn_analise_ok.setText("Marcar OK")
            self.btn_analise_ok.setIcon(MinimalIcons.check_circle(cor_inativo, filled=False))

    def _ao_clicar_btn_analise_ok(self, marcado: bool) -> None:
        if self._bloqueio_ui:
            return
        rec = self._obter_imagem_atual()
        if not rec:
            return
        rec.analise_ok = bool(marcado)
        self._bloqueio_ui = True
        self._atualizar_visual_botao_ok(rec.analise_ok)
        self._bloqueio_ui = False
        self._atualizar_item_atual_na_lista()
        self._atualizar_tabelas_interface()
        self._marcar_modificado()

    def _ao_alternar_checklist_por_id(self, record_id: str) -> None:
        rec = next((im for im in self.session.imagens if im.id == record_id), None)
        if not rec:
            return
        rec.analise_ok = not rec.analise_ok
        it = self._encontrar_item_arvore("imagem", rec.id)
        if it is not None:
            self._bloqueio_ui = True
            self.arvore_imagens.blockSignals(True)
            it.setData(0, ROLE_OK_ARVORE, bool(rec.analise_ok))
            self._atualizar_badges_pastas_na_arvore()
            self.arvore_imagens.blockSignals(False)
            self._bloqueio_ui = False
            self._atualizar_cabecalho_contagem_fotos()
            self.arvore_imagens.viewport().update()

        rec_atual = self._obter_imagem_atual()
        if rec_atual and rec_atual.id == rec.id:
            self._bloqueio_ui = True
            self._atualizar_visual_botao_ok(rec.analise_ok)
            self._bloqueio_ui = False

        self._atualizar_tabelas_interface()
        self._marcar_modificado()

    def _acao_marcar_ok_e_avancar(self) -> None:
        rec = self._obter_imagem_atual()
        if not rec:
            return
        if not rec.analise_ok:
            rec.analise_ok = True
            self._bloqueio_ui = True
            self._atualizar_visual_botao_ok(True)
            self._bloqueio_ui = False
            self._atualizar_item_atual_na_lista()
            self._atualizar_tabelas_interface()
            self._marcar_modificado()
        if self.indice_imagem_atual < len(self.session.imagens) - 1:
            self._navegar_foto(1)

    def _atualizar_estado_interface(self) -> None:
        tem_fotos = len(self.session.imagens) > 0
        tem_itens = tem_fotos or len(self.session.pastas) > 0
        self.stack_imagens.setCurrentIndex(1 if tem_fotos else 0)
        self.btn_remover_foto.setEnabled(tem_itens)
        self.btn_ant_foto.setEnabled(self.indice_imagem_atual > 0)
        self.btn_prox_foto.setEnabled(0 <= self.indice_imagem_atual < len(self.session.imagens) - 1)
        self.btn_ok_e_proxima.setEnabled(tem_fotos)

    def _recarregar_imagem_ativa(self, preservar_zoom: bool = True) -> None:
        self._atualizar_estado_interface()
        rec = self._obter_imagem_atual()
        if not rec:
            self.canvas_original.limpar()
            self.canvas_resultado.limpar()
            return

        # Sincroniza controles com o registro atual sem disparar loops
        self._bloqueio_ui = True
        self.edit_nome_arquivo_atual.setText(rec.filename)
        self.edit_nome_arquivo_atual.setCursorPosition(0)
        self.edit_rapido_grupo.setText(rec.grupo)
        self.edit_rapido_poco.setText(rec.poco)
        self.edit_rapido_tempo.setText("" if rec.tempo_h is None else f"{rec.tempo_h:g}")
        self._atualizar_visual_botao_ok(rec.analise_ok)

        mapa_btn = {"textura": 0, "intensidade": 1, "manual": 2}
        id_modo = mapa_btn.get(rec.modo, 0)
        if self.grupo_modo.button(id_modo):
            self.grupo_modo.button(id_modo).setChecked(True)
        cor_poly_inativo = "#CBD5E1" if self.tema_escuro else "#334155"
        self.btn_modo_manual.setIcon(
            MinimalIcons.polygon("#FFFFFF" if rec.modo == "manual" else cor_poly_inativo)
        )

        self.slider_sensibilidade.setValue(rec.sensibilidade)
        self.spin_sensibilidade.setValue(rec.sensibilidade)
        self.toggle_ocular.setChecked(rec.usar_mascara_ocular)
        self.toggle_inverter.setChecked(rec.inverter_intensidade)
        self.toggle_ocular.setVisible(rec.modo != "manual")
        self.toggle_inverter.setVisible(rec.modo == "intensidade")
        self.stack_controles_modo.setCurrentIndex(1 if rec.modo == "manual" else 0)
        self._bloqueio_ui = False

        # Processa imagem em ~4ms via cache LRU
        try:
            img_orig, img_over, area_um2 = processar_imagem_ferida(
                rec,
                self.session.escala_px_por_um,
                self.session.cache,
                poligono_em_desenho=self.poligono_em_aberto if rec.modo == "manual" else None,
            )
        except Exception as exc:
            self.lbl_area_atual.setText("Erro ao ler imagem")
            self.lbl_info_resolucao.setText(str(exc))
            return

        self.canvas_original.definir_pixmap(numpy_rgb_para_qpixmap(img_orig), preservar_zoom)
        self.canvas_resultado.definir_pixmap(numpy_rgb_para_qpixmap(img_over), preservar_zoom)
        self.canvas_resultado.atualizar_estado_poligono(
            rec.modo == "manual", self.poligono_em_aberto
        )

        area_exibida = rec.area_final_um2
        mm2 = area_exibida / 1_000_000.0
        area_str = f"{area_exibida:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        mm2_str = f"{mm2:.4f}".replace(".", ",")
        sufixo_edit = " (editada na tabela)" if rec.area_manual_tabela_um2 is not None else ""
        self.lbl_area_atual.setText(f"Área: {area_str} µm²  ({mm2_str} mm²){sufixo_edit}")
        self.lbl_info_resolucao.setText(
            f"Foto {self.indice_imagem_atual + 1} de {len(self.session.imagens)}  •  "
            f"{rec.orig_w_real}×{rec.orig_h_real} px"
        )
        self.btn_fechar_poly.setEnabled(len(self.poligono_em_aberto) >= 3)
        self.btn_desfazer_pt.setEnabled(len(self.poligono_em_aberto) > 0)
        self.btn_limpar_poly.setEnabled(bool(self.poligono_em_aberto or rec.poligonos))

        self._atualizar_item_atual_na_lista()

    def _ajustar_zoom_ambos(self) -> None:
        self.canvas_original.ajustar_a_tela()
        self.canvas_resultado.ajustar_a_tela()

    # ------------------------------------------------------------------
    # EVENTOS DE CONTROLE DA IMAGEM E DESENHO MANUAL
    # ------------------------------------------------------------------
    def _ao_editar_titulo_projeto(self) -> None:
        if self._bloqueio_ui:
            return
        novo = self.edit_titulo_projeto.text().strip() or "Novo Ensaio de Migração"
        if novo != self.session.titulo_ensaio:
            self.session.titulo_ensaio = novo
            self._marcar_modificado()

    def _ao_renomear_foto_cabecalho(self) -> None:
        if self._bloqueio_ui:
            return
        rec = self._obter_imagem_atual()
        if not rec:
            return
        novo_nome = self.edit_nome_arquivo_atual.text().strip()
        if not novo_nome:
            self._bloqueio_ui = True
            self.edit_nome_arquivo_atual.setText(rec.filename)
            self._bloqueio_ui = False
            return
        if novo_nome != rec.filename:
            self.session.renomear_imagem(rec.id, novo_nome)
            self._atualizar_item_atual_na_lista()
            self._atualizar_tabelas_interface()
            self._marcar_modificado()

    def _ao_alterar_escala(self, valor: float) -> None:
        if self._bloqueio_ui:
            return
        self.session.escala_px_por_um = float(valor)
        self.session.recalcular_todas_areas()
        self._reconstruir_lista_lateral()
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._atualizar_tabelas_interface()
        self._marcar_modificado(continuo=True)

    def _ao_editar_metadados_rapidos(self) -> None:
        if self._bloqueio_ui:
            return
        rec = self._obter_imagem_atual()
        if not rec:
            return
        rec.grupo = self.edit_rapido_grupo.text().strip()
        rec.poco = self.edit_rapido_poco.text().strip()
        txt_t = self.edit_rapido_tempo.text().strip().replace(",", ".")
        if txt_t == "":
            rec.tempo_h = None
        else:
            try:
                rec.tempo_h = float(txt_t)
            except ValueError:
                pass
        self._atualizar_item_atual_na_lista()
        self._atualizar_tabelas_interface()
        self._marcar_modificado()

    def _ao_trocar_modo_imagem(self, id_btn: int) -> None:
        if self._bloqueio_ui:
            return
        rec = self._obter_imagem_atual()
        if not rec:
            return
        rec.modo = {0: "textura", 1: "intensidade", 2: "manual"}.get(id_btn, "textura")
        rec.area_manual_tabela_um2 = None
        self.poligono_em_aberto.clear()
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._marcar_modificado()

    def _ao_mover_slider_sensibilidade(self, valor: int) -> None:
        if self._bloqueio_ui:
            return
        rec = self._obter_imagem_atual()
        if not rec:
            return
        self._bloqueio_ui = True
        self.spin_sensibilidade.setValue(valor)
        self._bloqueio_ui = False
        rec.sensibilidade = int(valor)
        rec.area_manual_tabela_um2 = None
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._marcar_modificado(continuo=True)

    def _ao_alterar_spin_sensibilidade(self, valor: int) -> None:
        if self._bloqueio_ui:
            return
        self.slider_sensibilidade.setValue(valor)

    def _ao_alternar_opcoes_auto(self) -> None:
        if self._bloqueio_ui:
            return
        rec = self._obter_imagem_atual()
        if not rec:
            return
        rec.usar_mascara_ocular = self.toggle_ocular.isChecked()
        rec.inverter_intensidade = self.toggle_inverter.isChecked()
        rec.area_manual_tabela_um2 = None
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._marcar_modificado()

    def _adicionar_ponto_poligono(self, xn: float, yn: float) -> None:
        rec = self._obter_imagem_atual()
        if not rec or rec.modo != "manual":
            return
        self.poligono_em_aberto.append((xn, yn))
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._registrar_alteracao_historico(continuo=False)

    def _fechar_poligono_atual(self) -> None:
        rec = self._obter_imagem_atual()
        if not rec or len(self.poligono_em_aberto) < 3:
            return
        rec.poligonos.append(list(self.poligono_em_aberto))
        rec.area_manual_tabela_um2 = None
        self.poligono_em_aberto.clear()
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._marcar_modificado()

    def _desfazer_ponto_poligono(self) -> None:
        rec = self._obter_imagem_atual()
        if not rec:
            return
        if self.poligono_em_aberto:
            self.poligono_em_aberto.pop()
            self._recarregar_imagem_ativa(preservar_zoom=True)
            self._registrar_alteracao_historico(continuo=False)
        elif rec.poligonos:
            rec.poligonos.pop()
            rec.area_manual_tabela_um2 = None
            self._recarregar_imagem_ativa(preservar_zoom=True)
            self._marcar_modificado()

    def _limpar_poligonos_imagem(self) -> None:
        rec = self._obter_imagem_atual()
        if not rec:
            return
        self.poligono_em_aberto.clear()
        rec.poligonos.clear()
        rec.area_manual_tabela_um2 = None
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._marcar_modificado()

    # ------------------------------------------------------------------
    # TABELA EDITÁVEL E EXPORTAÇÃO EXCEL / CSV (SEM % FECHAMENTO E SEM RESUMO)
    # ------------------------------------------------------------------
    def _atualizar_tabelas_interface(self) -> None:
        df = self.session.construir_dataframe_tabela()

        self._bloqueio_ui = True
        self.tabela_resultados.blockSignals(True)
        self.tabela_resultados.setRowCount(len(df))

        cor_auto_bg = QColor("#162032" if self.tema_escuro else "#F1F5F9")
        cor_auto_fg = QColor("#94A3B8" if self.tema_escuro else "#334155")

        for r_idx, (_, row) in enumerate(df.iterrows()):
            tipo_linha = str(row["_tipo"])
            id_linha = str(row["_id"])
            ok_bool = bool(row["OK"])

            # Coluna 0: Checkbox OK de validação da análise
            it_ok = QTableWidgetItem()
            it_ok.setData(Qt.ItemDataRole.UserRole, (tipo_linha, id_linha))
            it_ok.setFlags(
                Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsUserCheckable
            )
            it_ok.setCheckState(
                Qt.CheckState.Checked if ok_bool else Qt.CheckState.Unchecked
            )
            self.tabela_resultados.setItem(r_idx, self.COL_OK, it_ok)

            valores_exibicao = [
                (self.COL_ARQUIVO, str(row["Arquivo"])),
                (self.COL_GRUPO, str(row["Grupo / Tratamento"])),
                (self.COL_POCO, str(row["Poço / Réplica"])),
                (self.COL_TEMPO, "" if pd.isna(row["Tempo (h)"]) else f"{float(row['Tempo (h)']):g}"),
                (
                    self.COL_AREA_UM2,
                    "" if pd.isna(row["Área da Ferida (µm²)"]) else f"{float(row['Área da Ferida (µm²)']):.2f}",
                ),
                (
                    self.COL_AREA_MM2,
                    "—" if pd.isna(row["Área da Ferida (mm²)"]) else f"{float(row['Área da Ferida (mm²)']):.4f}",
                ),
                (self.COL_OBS, str(row["Observações"])),
            ]

            for c_idx, texto in valores_exibicao:
                it = QTableWidgetItem(texto)
                it.setData(Qt.ItemDataRole.UserRole, (tipo_linha, id_linha))

                if c_idx == self.COL_AREA_MM2:
                    it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    it.setBackground(QBrush(cor_auto_bg))
                    it.setForeground(QBrush(cor_auto_fg))

                if c_idx in (self.COL_TEMPO, self.COL_AREA_UM2, self.COL_AREA_MM2):
                    it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

                self.tabela_resultados.setItem(r_idx, c_idx, it)

        self.tabela_resultados.blockSignals(False)
        self._bloqueio_ui = False

    def _persistir_linha_tabela_no_modelo(self, row: int) -> None:
        it_ref = self.tabela_resultados.item(row, self.COL_OK)
        if not it_ref:
            return
        meta = it_ref.data(Qt.ItemDataRole.UserRole)
        if not meta:
            return
        tipo_linha, id_linha = meta
        ok_marcado = it_ref.checkState() == Qt.CheckState.Checked

        def txt_col(c: int) -> str:
            it = self.tabela_resultados.item(row, c)
            return it.text().strip() if it else ""

        arq_txt = txt_col(self.COL_ARQUIVO)
        grupo_txt = txt_col(self.COL_GRUPO)
        poco_txt = txt_col(self.COL_POCO)
        tempo_str = txt_col(self.COL_TEMPO).replace(",", ".")
        area_str = txt_col(self.COL_AREA_UM2).replace(",", ".")
        obs_txt = txt_col(self.COL_OBS)

        tempo_val: Optional[float] = None
        if tempo_str != "":
            try:
                tempo_val = float(tempo_str)
            except ValueError:
                tempo_val = None

        if tipo_linha == "imagem":
            rec = next((im for im in self.session.imagens if im.id == id_linha), None)
            if rec:
                rec.analise_ok = ok_marcado
                if arq_txt:
                    rec.filename = arq_txt
                rec.grupo = grupo_txt
                rec.poco = poco_txt
                rec.tempo_h = tempo_val
                rec.observacoes = obs_txt
                try:
                    nova_area = float(area_str)
                    if abs(nova_area - rec.area_calculada_um2) > 0.01:
                        rec.area_manual_tabela_um2 = nova_area
                    else:
                        rec.area_manual_tabela_um2 = None
                except ValueError:
                    pass
        else:
            ext = next((e for e in self.session.linhas_extras if e.id == id_linha), None)
            if ext:
                ext.analise_ok = ok_marcado
                ext.arquivo = arq_txt or "Entrada Manual"
                ext.grupo = grupo_txt
                ext.poco = poco_txt
                ext.tempo_h = tempo_val
                ext.observacoes = obs_txt
                try:
                    ext.area_um2 = float(area_str)
                except ValueError:
                    pass

    def _ao_editar_celula_tabela(self, item: QTableWidgetItem) -> None:
        if self._bloqueio_ui:
            return
        self._persistir_linha_tabela_no_modelo(item.row())
        self._atualizar_tabelas_interface()
        self._reconstruir_lista_lateral()
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._marcar_modificado()

    def _ao_colar_multiplas_celulas(self) -> None:
        for r in range(self.tabela_resultados.rowCount()):
            self._persistir_linha_tabela_no_modelo(r)
        self._atualizar_tabelas_interface()
        self._reconstruir_lista_lateral()
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._marcar_modificado()

    def _acao_aplicar_lote_tabela(self) -> None:
        linhas_sel = sorted({idx.row() for idx in self.tabela_resultados.selectedIndexes()})
        if not linhas_sel:
            QMessageBox.information(
                self,
                "Selecione Linhas",
                "Selecione uma ou mais células/linhas na tabela antes de aplicar o preenchimento em lote.",
            )
            return

        g_novo = self.edit_lote_grupo.text().strip()
        p_novo = self.edit_lote_poco.text().strip()
        t_txt = self.edit_lote_tempo.text().strip().replace(",", ".")

        self.tabela_resultados.blockSignals(True)
        for r in linhas_sel:
            if g_novo and self.tabela_resultados.item(r, self.COL_GRUPO):
                self.tabela_resultados.item(r, self.COL_GRUPO).setText(g_novo)
            if p_novo and self.tabela_resultados.item(r, self.COL_POCO):
                self.tabela_resultados.item(r, self.COL_POCO).setText(p_novo)
            if t_txt != "" and self.tabela_resultados.item(r, self.COL_TEMPO):
                self.tabela_resultados.item(r, self.COL_TEMPO).setText(t_txt)
        self.tabela_resultados.blockSignals(False)

        for r in linhas_sel:
            self._persistir_linha_tabela_no_modelo(r)

        self._atualizar_tabelas_interface()
        self._reconstruir_lista_lateral()
        self._recarregar_imagem_ativa(preservar_zoom=True)
        self._marcar_modificado()

    def _acao_adicionar_linha_manual(self) -> None:
        self.session.linhas_extras.append(ExtraTableRow())
        self._atualizar_tabelas_interface()
        self._marcar_modificado()

    def _acao_excluir_linhas_tabela(self) -> None:
        linhas_sel = sorted({idx.row() for idx in self.tabela_resultados.selectedIndexes()}, reverse=True)
        if not linhas_sel:
            return
        ids_img_rem = set()
        ids_ext_rem = set()
        for r in linhas_sel:
            it = self.tabela_resultados.item(r, 0)
            if it and it.data(Qt.ItemDataRole.UserRole):
                tipo, id_item = it.data(Qt.ItemDataRole.UserRole)
                if tipo == "imagem":
                    ids_img_rem.add(id_item)
                else:
                    ids_ext_rem.add(id_item)

        if ids_img_rem:
            resp = QMessageBox.question(
                self,
                "Remover Imagens Selecionadas?",
                f"Você selecionou {len(ids_img_rem)} linha(s) vinculada(s) a imagens do ensaio.\n"
                f"Deseja remover essa(s) imagem(ns) do ensaio?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if resp != QMessageBox.StandardButton.Yes:
                ids_img_rem.clear()

        for id_im in ids_img_rem:
            self.session.remover_imagem(id_im)
        if ids_ext_rem:
            self.session.linhas_extras = [
                e for e in self.session.linhas_extras if e.id not in ids_ext_rem
            ]

        if not self.session.imagens:
            self.indice_imagem_atual = -1
        else:
            self.indice_imagem_atual = min(max(0, self.indice_imagem_atual), len(self.session.imagens) - 1)

        self._reconstruir_lista_lateral()
        self._recarregar_imagem_ativa(preservar_zoom=False)
        self._atualizar_tabelas_interface()
        self._marcar_modificado()

    def _acao_copiar_tabela_completa(self) -> None:
        df = self.session.construir_dataframe_tabela()
        if df.empty:
            return
        cols = [
            "Arquivo",
            "Grupo / Tratamento",
            "Poço / Réplica",
            "Tempo (h)",
            "Área da Ferida (µm²)",
            "Área da Ferida (mm²)",
            "Observações",
        ]
        QApplication.clipboard().setText(df[cols].to_csv(sep="\t", index=False))
        QMessageBox.information(
            self,
            "Tabela Copiada",
            "A tabela completa foi copiada para a área de transferência.\n"
            "Você pode colar diretamente no Excel ou GraphPad Prism (Ctrl+V).",
        )

    def acao_exportar_excel(self) -> None:
        if not self.session.imagens and not self.session.linhas_extras:
            QMessageBox.information(
                self, "Sem Dados", "Adicione fotos ou linhas na tabela antes de exportar."
            )
            return
        sugestao = f"{self.session.titulo_ensaio.strip() or 'resultados_latox'}.xlsx"
        caminho, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar Planilha Excel (.xlsx)",
            sugestao,
            "Planilha Excel (*.xlsx)",
        )
        if not caminho:
            return
        if not caminho.lower().endswith(".xlsx"):
            caminho += ".xlsx"

        try:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            self.session.exportar_excel(caminho)
            QApplication.restoreOverrideCursor()
            QMessageBox.information(
                self,
                "Planilha Exportada",
                f"Arquivo Excel salvo com sucesso em:\n{caminho}",
            )
        except Exception as exc:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(
                self,
                "Erro ao Exportar Excel",
                f"Não foi possível salvar a planilha Excel:\n{exc}",
            )

    def acao_exportar_csv(self) -> None:
        if not self.session.imagens and not self.session.linhas_extras:
            QMessageBox.information(
                self, "Sem Dados", "Adicione fotos ou linhas na tabela antes de exportar."
            )
            return
        sugestao = f"{self.session.titulo_ensaio.strip() or 'resultados_latox'}.csv"
        caminho, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar CSV (Compatível com Excel PT-BR)",
            sugestao,
            "Arquivo CSV (*.csv)",
        )
        if not caminho:
            return
        if not caminho.lower().endswith(".csv"):
            caminho += ".csv"

        try:
            self.session.exportar_csv_ptbr(caminho)
            QMessageBox.information(
                self,
                "CSV Exportado",
                f"Arquivo CSV salvo com sucesso em:\n{caminho}",
            )
        except Exception as exc:
            QMessageBox.critical(
                self, "Erro ao Exportar CSV", f"Não foi possível salvar o CSV:\n{exc}"
            )

    # ------------------------------------------------------------------
    # TUTORIAL INTERATIVO DE PRIMEIRO ACESSO
    # ------------------------------------------------------------------
    def _inicializar_pos_abertura(self, caminho_sessao_inicial: Optional[str]) -> None:
        if caminho_sessao_inicial and os.path.isfile(caminho_sessao_inicial):
            self._abrir_sessao_caminho(caminho_sessao_inicial)
        else:
            self._verificar_recuperacao_autosave()

        precisa_tutorial = (
            not self._preferencias.get("tutorial_visto", False)
            or int(self._preferencias.get("tutorial_versao", 0)) < VERSAO_TUTORIAL_ATUAL
        )
        if not self._suprimir_tutorial and precisa_tutorial:
            QTimer.singleShot(250, lambda: self.iniciar_tutorial(primeiro_uso=True))

        if self._verificar_atualizacoes:
            QTimer.singleShot(1200, self._iniciar_verificacao_atualizacao)

    # ------------------------------------------------------------------
    # VERIFICADOR AUTOMÁTICO DE ATUALIZAÇÕES (GITHUB RELEASES)
    # ------------------------------------------------------------------
    def _iniciar_verificacao_atualizacao(self) -> None:
        if self._thread_update is not None and self._thread_update.isRunning():
            return
        self._thread_update = UpdateCheckerThread(versao_atual=APP_VERSION, parent=self)
        self._thread_update.resultadoPronto.connect(self._ao_receber_resultado_atualizacao)
        self._thread_update.start()

    def _ao_receber_resultado_atualizacao(self, info: Optional[dict]) -> None:
        if not info:
            return
        versao_nova = str(info.get("versao_nova") or "").strip()
        if not versao_nova:
            return
        if versao_nova == str(self._preferencias.get("versao_ignorada") or "").strip():
            return

        self._info_atualizacao = info
        cor_ic_upd = "#99F6E4" if self.tema_escuro else "#00525E"
        self.btn_atualizacao_disponivel.setIcon(MinimalIcons.download(cor_ic_upd))
        self.btn_atualizacao_disponivel.setText(f"Nova versão v{versao_nova} disponível")
        self.btn_atualizacao_disponivel.setVisible(True)

        # Se o tutorial de 1º acesso estiver aberto, aguarda concluir antes de abrir o pop-up
        if self._overlay_tutorial is not None and self._overlay_tutorial.isVisible():
            self._exibir_dialogo_update_apos_tutorial = True
            return

        self._abrir_dialogo_atualizacao()

    def _abrir_dialogo_atualizacao(self) -> None:
        if not self._info_atualizacao:
            return
        dlg = UpdateAvailableDialog(
            self._info_atualizacao,
            tema_escuro=self.tema_escuro,
            parent=self,
        )
        dlg.exec()
        if dlg.acao_escolhida == "ignorar":
            v_nova = str(self._info_atualizacao.get("versao_nova") or "").strip()
            self._preferencias["versao_ignorada"] = v_nova
            salvar_preferencias_usuario(self._preferencias)
            self.btn_atualizacao_disponivel.setVisible(False)

    def _marcar_tutorial_como_visto(self) -> None:
        if (
            not self._preferencias.get("tutorial_visto", False)
            or int(self._preferencias.get("tutorial_versao", 0)) < VERSAO_TUTORIAL_ATUAL
        ):
            self._preferencias["tutorial_visto"] = True
            self._preferencias["tutorial_versao"] = VERSAO_TUTORIAL_ATUAL
            salvar_preferencias_usuario(self._preferencias)

    def iniciar_tutorial(self, primeiro_uso: bool = False) -> None:
        """Exibe os pop-ups guiados destacando o fluxo completo de análise no aplicativo."""
        if self._overlay_tutorial is not None:
            self._overlay_tutorial.encerrar()
            self._overlay_tutorial = None

        # Já marca como exibido no 1º acesso para garantir que da 2ª abertura em diante
        # nunca mais apareça automaticamente (mesmo se a janela for fechada no meio).
        if primeiro_uso:
            self._marcar_tutorial_como_visto()

        self._vista_antes_tutorial = self.stack_principal.currentIndex()

        def mostrar_boas_vindas() -> None:
            self._alternar_vista_principal(0)
            self.stack_imagens.setCurrentIndex(0)

        def mostrar_controles_foto() -> None:
            self._alternar_vista_principal(0)
            self.stack_imagens.setCurrentIndex(1)
            self.stack_controles_modo.setCurrentIndex(0)

        def mostrar_tabela() -> None:
            self._alternar_vista_principal(1)

        passos: List[Tuple[QWidget, str, str, Optional[Callable[[], None]]]] = [
            (
                self.bloco_boas_vindas,
                "1. Adicione as fotos dos poços",
                "Arraste e solte suas imagens (ou pastas inteiras) nesta área central, ou clique em "
                "Selecionar Fotos do Computador. Você também pode reabrir uma sessão salva (.latox).",
                mostrar_boas_vindas,
            ),
            (
                self.container_lista_fotos,
                "2. Organize em grupos, renomeie e valide",
                "Agrupe fotos em pastas estilo Photoshop (Ctrl+G), dê duplo-clique para renomear "
                "qualquer foto ou pasta e clique no quadradinho à esquerda para marcar Análise OK.",
                mostrar_boas_vindas,
            ),
            (
                self.painel_auto,
                "3. Ajuste a sensibilidade da IA",
                "Se a detecção automática pegar área a mais ou a menos, deslize esta barra para "
                "refinar a sensibilidade em tempo real. Clique em Auto (0) para voltar ao padrão.",
                mostrar_controles_foto,
            ),
            (
                self.btn_modo_manual,
                "4. Ajuste manual por polígono",
                "Quando preferir delimitar manualmente, ative o Desenho Manual e clique nos vértices "
                "da ferida no quadro da direita (duplo-clique fecha a área). Ctrl+Z / Ctrl+Y desfazem ou refazem.",
                mostrar_controles_foto,
            ),
            (
                self.btn_analise_ok,
                "5. Checklist de análise concluída",
                "Quando a marcação da foto estiver aprovada, clique em Marcar OK (ou use 'OK e Próxima' "
                "no rodapé) para validar o poço e acompanhar o progresso do ensaio.",
                mostrar_controles_foto,
            ),
            (
                self.tabela_resultados,
                "6. Área da Tabela Editável",
                "Dê duplo-clique em qualquer célula para editar nomes, grupos, poços, tempos ou áreas. "
                "Use Ctrl+C / Ctrl+V como no Excel ou preencha várias linhas selecionadas de uma vez na barra acima.",
                mostrar_tabela,
            ),
            (
                self.container_exportar_tabela,
                "7. Exporte sua tabela pronta",
                "Ao finalizar, clique em Baixar Planilha Excel (.xlsx) ou Baixar CSV para exportar "
                "os resultados formatados. Use Salvar Sessão (.latox) no topo se quiser continuar depois.",
                mostrar_tabela,
            ),
        ]

        overlay = TutorialCoachOverlay(
            self,
            passos=passos,
            tema_escuro=self.tema_escuro,
            primeiro_uso=primeiro_uso,
        )
        overlay.concluido.connect(self._ao_concluir_tutorial)
        self._overlay_tutorial = overlay
        overlay.show()
        overlay.raise_()
        overlay.reposicionar()
        overlay.setFocus()

    def _ao_concluir_tutorial(self) -> None:
        self._overlay_tutorial = None
        self._marcar_tutorial_como_visto()
        vista_orig = getattr(self, "_vista_antes_tutorial", 0)
        self._alternar_vista_principal(vista_orig)
        self._atualizar_estado_interface()
        if self._obter_imagem_atual() is not None:
            self._recarregar_imagem_ativa(preservar_zoom=True)
        if self._exibir_dialogo_update_apos_tutorial and self._info_atualizacao:
            self._exibir_dialogo_update_apos_tutorial = False
            QTimer.singleShot(250, self._abrir_dialogo_atualizacao)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._overlay_tutorial is not None and self._overlay_tutorial.isVisible():
            self._overlay_tutorial.reposicionar()

    def closeEvent(self, event) -> None:
        if self._confirmar_descarte_se_modificado():
            if self._thread_update is not None and self._thread_update.isRunning():
                self._thread_update.quit()
                self._thread_update.wait(1000)
            app_inst = QApplication.instance()
            if app_inst is not None:
                app_inst.removeEventFilter(self)
            AssaySession.limpar_autosave()
            event.accept()
        else:
            event.ignore()


def main() -> None:
    # Suporte High-DPI nítido no Windows 11, macOS e Linux
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("LATOX WoundHeal")
    app.setOrganizationName("LATOX")
    if sys.platform == "win32":
        app.setFont(QFont("Segoe UI", 10))

    if "--self-test" in sys.argv:
        janela = LatoxWoundHealWindow(suprimir_tutorial=True, verificar_atualizacoes=False)
        icone_ok = os.path.isfile(resource_path(os.path.join("assets", "latox_icon.ico")))
        logo_ok = os.path.isfile(resource_path(os.path.join("assets", "latox_wordmark_white.png")))
        assert icone_ok and logo_ok, "Assets LATOX ausentes no pacote executável!"
        QTimer.singleShot(250, janela.close)
        janela.show()
        sys.exit(app.exec())

    sessao_arg = sys.argv[1] if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]) else None
    janela = LatoxWoundHealWindow(caminho_sessao_inicial=sessao_arg)
    janela.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
