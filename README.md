<p align="center">
  <img src="assets/latox_wordmark_teal.png" alt="LATOX WoundHeal" width="260" />
</p>

<h2 align="center">LATOX WoundHeal Desktop</h2>
<p align="center">
  Aplicativo nativo 100% Python para análise automatizada e manual de ensaios de migração celular (<em>Wound Healing Assay</em>), desenvolvido para o <strong>LATOX</strong>.
</p>

---

## Download (Windows, macOS e Linux)

Baixe a versão mais recente diretamente na aba **Releases**:

- **Windows (64-bit):** [Baixar `LATOX_WoundHeal-Windows.exe`](https://github.com/CostaRafick/woundheal-ai/releases/latest)
- **macOS:** [Baixar `LATOX_WoundHeal-macOS.zip`](https://github.com/CostaRafick/woundheal-ai/releases/latest) *(extraia e abra `LATOX_WoundHeal.app`)*
- **Linux (x86_64):** [Baixar `LATOX_WoundHeal-Linux.tar.gz`](https://github.com/CostaRafick/woundheal-ai/releases/latest) *(extraia e execute `./LATOX_WoundHeal`)*

> **Notificação automática de atualizações:** sempre que uma nova versão for publicada aqui no GitHub, todos os usuários com o aplicativo instalado receberão automaticamente um aviso ao abrir o programa com o link direto para baixar a atualização.

---

## Principais Recursos

- **Processamento local sem travamentos:** carrega dezenas ou centenas de fotos (`.PNG`, `.JPG`, `.JPEG`, `.TIF`, `.BMP`) com cache LRU otimizado.
- **Detecção automática e ajuste manual:** com **filtro ocular para microscópios** e **Desenho Manual por Polígono**.
- **Organização** agrupe fotos em pastas (`Ctrl+G`), desagrupe (`Ctrl+Shift+G`), arraste e solte, renomeie com **duplo-clique** e valide cada poço com o **checklist Análise OK**.
- **Tabela editável + Excel:** edição direta de células, preenchimento em lote e exportação para **Excel (`.xlsx`)** e **CSV (PT-BR)**.
- **Sessões portáteis (`.latox`):** salve todo o ensaio (fotos, grupos, ajustes e tabela) em um único arquivo para continuar depois ou enviar para colegas.

---

## Materiais e Métodos (Metodologia Computacional)

A quantificação da área acelular em ensaios de migração celular (*Wound Healing / Scratch Assay*) no **LATOX WoundHeal** é executada por um *pipeline* determinístico de visão computacional implementado em **Python 3.11**, utilizando as bibliotecas **OpenCV (`cv2`)**, **NumPy** e **Pillow (PIL)**.

### 1. Pré-processamento e Padronização Espacial
1. **Leitura e orientação:** As fotomicrografias (`.PNG`, `.JPG`, `.JPEG`, `.TIF`, `.BMP`) têm metadados de rotação corrigidos (`ImageOps.exif_transpose`).
2. **Reamostragem proporcional:** Imagens cuja maior dimensão exceda 1000 px são redimensionadas proporcionalmente por interpolação **Lanczos** (`Image.Resampling.LANCZOS`), preservando a razão de aspecto e registrando o fator linear de redimensionamento `r` (`r = 1,0` para imagens até 1000 px). Em seguida, a imagem é convertida para escala de cinza de 8 bits (intensidades de 0 a 255).
3. **Remoção automática de vinheta ocular (opcional):** Para eliminar bordas escuras da ocular do microscópio, aplica-se suavização Gaussiana intensa com *kernel* 31 × 31 px (`cv2.GaussianBlur`), seguida de limiarização binária fixa (`T = 40`, `cv2.THRESH_BINARY`) e seleção do maior contorno externo do campo iluminado. Quando o campo útil ocupa menos de 97% da área total do quadro, aplica-se **erosão morfológica** (`cv2.erode`, 1 iteração) com elemento estruturante elíptico de 45 × 45 px (`cv2.MORPH_ELLIPSE`).
4. **Atenuação de ruído:** Antes da segmentação celular, a imagem em tons de cinza é filtrada com suavização Gaussiana de *kernel* 5 × 5 px (`cv2.GaussianBlur`, desvio-padrão automático), reduzindo ruídos ópticos de alta frequência sem descaracterizar as bordas celulares.

### 2. Segmentação da Fenda (*Wound Gap*)
O software disponibiliza dois métodos automáticos baseados em **OpenCV** e um modo vetorial manual para controle de qualidade:

* **Modo Textura / Bordas (Detecção de Canny + Morfologia Matemática):** Recomendado para microscopia óptica de campo claro e contraste de fase, onde o interior da fenda é homogêneo e a monocamada celular apresenta alta densidade de gradientes.
  1. Aplica-se o algoritmo de **detecção de bordas de Canny** (`cv2.Canny`) com limiar inferior de histerese padrão `T_inf = 15` no modo automático (ou ajustável de 1 a 255) e limiar superior `T_sup = min(255, 3 × T_inf)`.
  2. Para unir os contornos celulares fragmentados em uma massa contínua representando a monocamada confluente, aplica-se **dilatação morfológica** (`cv2.dilate`, 2 iterações) seguida de **fechamento morfológico** (`cv2.morphologyEx` com `cv2.MORPH_CLOSE`, 2 iterações), ambos utilizando elemento estruturante elíptico de 15 × 15 px (`cv2.MORPH_ELLIPSE`).
  3. A máscara da área acelular é obtida pela inversão lógica bit a bit (`cv2.bitwise_not`) da monocamada segmentada.

* **Modo Intensidade (Limiarização de Otsu + Morfologia Matemática):** Recomendado para imagens com contraste de luminância bem definido entre a monocamada celular e o fundo (incluindo suporte a inversão de polaridade para fundo escuro/fluorescência).
  1. No modo automático, aplica-se a **limiarização bimodal de Otsu** (`cv2.THRESH_BINARY + cv2.THRESH_OTSU`), determinando automaticamente o limiar ótimo global que minimiza a variância intraclasse do histograma de intensidades (permitindo também ajuste fino manual entre 1 e 255).
  2. A imagem binarizada passa por **fechamento morfológico** (`cv2.MORPH_CLOSE`, 3 iterações) com elemento estruturante elíptico de 15 × 15 px (`cv2.MORPH_ELLIPSE`) para preenchimento de lacunas intracelulares, seguido de inversão lógica (`cv2.bitwise_not`).

* **Modo Poligonal Manual (Validação e Casos Críticos):** Em fotomicrografias com presença de detritos celulares (*debris*) ou artefatos de iluminação severos, permite-se a delimitação vetorial direta das margens da fenda por polígonos normalizados rasterizados em máscara binária (`cv2.fillPoly`).

### 3. Isolamento do Contorno e Conversão Métrica
Nos modos automáticos, a máscara da ferida sofre interseção lógica (`cv2.bitwise_and`) com a máscara limpa do campo ocular. Os contornos externos são extraídos (`cv2.findContours` via `cv2.RETR_EXTERNAL` e `cv2.CHAIN_APPROX_SIMPLE`), isolando-se a fenda principal pelo componente conexo de maior área planar (`cv2.contourArea`).

A área segmentada em pixels na resolução de processamento ($A_{\text{px}}$) é convertida para unidades métricas reais ($\mu\text{m}^2$ e $\text{mm}^2$) a partir da calibração espacial do microscópio ($s$, em $\text{px}/\mu\text{m}$) e do fator de redimensionamento ($r$):

$$A_{\mu\text{m}^2} = \frac{A_{\text{px}}}{(s \cdot r)^2}, \qquad A_{\text{mm}^2} = \frac{A_{\mu\text{m}^2}}{10^6}$$
