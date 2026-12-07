import streamlit as st
import cv2
import numpy as np
import pandas as pd
from PIL import Image
from streamlit_drawable_canvas import st_canvas
from io import BytesIO
import gc # Importado para gestão manual de memória RAM

try:
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_DISPONIVEL = True
except ImportError:
    OPENPYXL_DISPONIVEL = False


def criar_df_inicial(lista_resultados):
    """Cria o DataFrame base editável a partir das imagens processadas."""
    linhas = []
    for item in lista_resultados:
        linhas.append({
            "Arquivo": item["Arquivo"],
            "Grupo / Tratamento": "",
            "Poço / Réplica": "",
            "Tempo (h)": None,
            "Área da Ferida (µm²)": float(item["Área da Ferida (µm²)"]),
            "Observações": "",
        })
    df = pd.DataFrame(linhas, columns=[
        "Arquivo",
        "Grupo / Tratamento",
        "Poço / Réplica",
        "Tempo (h)",
        "Área da Ferida (µm²)",
        "Observações",
    ])
    df["Tempo (h)"] = pd.to_numeric(df["Tempo (h)"], errors="coerce")
    df["Área da Ferida (µm²)"] = pd.to_numeric(df["Área da Ferida (µm²)"], errors="coerce")
    return df


def sincronizar_tabela_ensaio(lista_resultados):
    """
    Mantém as edições manuais do usuário (Grupo, Poço, Tempo, Observações e linhas extras)
    enquanto atualiza automaticamente as áreas quando sliders, escala ou uploads mudam.
    """
    # Garante chaves únicas caso existam arquivos com mesmo nome
    mapa_atual = {}
    contagem_nomes = {}
    resultados_unicos = []
    for item in lista_resultados:
        nome_base = item["Arquivo"]
        if nome_base in contagem_nomes:
            contagem_nomes[nome_base] += 1
            nome_unico = f"{nome_base} ({contagem_nomes[nome_base]})"
        else:
            contagem_nomes[nome_base] = 1
            nome_unico = nome_base
        area_val = float(item["Área da Ferida (µm²)"])
        mapa_atual[nome_unico] = area_val
        resultados_unicos.append({"Arquivo": nome_unico, "Área da Ferida (µm²)": area_val})

    if "df_base_editor" not in st.session_state:
        st.session_state["df_base_editor"] = criar_df_inicial(resultados_unicos)
        st.session_state["mapa_areas_anterior"] = mapa_atual.copy()
        st.session_state["editor_version"] = 0
        return

    mapa_ant = st.session_state.get("mapa_areas_anterior", {})
    if mapa_atual != mapa_ant:
        df_prev = st.session_state.get("ultimo_df_editado", st.session_state["df_base_editor"]).copy()
        novas_linhas = []
        arquivos_presentes = set()

        for _, row in df_prev.iterrows():
            arq = "" if pd.isna(row.get("Arquivo")) else str(row.get("Arquivo"))
            if arq in mapa_atual:
                arquivos_presentes.add(arq)
                nova_linha = row.to_dict()
                # Atualiza a área apenas se o cálculo da imagem mudou
                if mapa_atual[arq] != mapa_ant.get(arq):
                    nova_linha["Área da Ferida (µm²)"] = mapa_atual[arq]
                novas_linhas.append(nova_linha)
            elif arq not in mapa_ant:
                # Preserva linhas adicionadas manualmente pelo usuário na tabela
                novas_linhas.append(row.to_dict())

        # Adiciona imagens recém-carregadas (ou cujo ajuste foi alterado após exclusão)
        for item in resultados_unicos:
            arq = item["Arquivo"]
            if arq not in arquivos_presentes and (arq not in mapa_ant or mapa_atual[arq] != mapa_ant.get(arq)):
                novas_linhas.append({
                    "Arquivo": arq,
                    "Grupo / Tratamento": "",
                    "Poço / Réplica": "",
                    "Tempo (h)": None,
                    "Área da Ferida (µm²)": item["Área da Ferida (µm²)"],
                    "Observações": "",
                })

        df_novo = pd.DataFrame(novas_linhas, columns=[
            "Arquivo",
            "Grupo / Tratamento",
            "Poço / Réplica",
            "Tempo (h)",
            "Área da Ferida (µm²)",
            "Observações",
        ])
        df_novo["Tempo (h)"] = pd.to_numeric(df_novo["Tempo (h)"], errors="coerce")
        df_novo["Área da Ferida (µm²)"] = pd.to_numeric(df_novo["Área da Ferida (µm²)"], errors="coerce")

        st.session_state["df_base_editor"] = df_novo
        st.session_state["mapa_areas_anterior"] = mapa_atual.copy()
        st.session_state["editor_version"] = st.session_state.get("editor_version", 0) + 1


def calcular_metricas_ensaio(df_editado):
    """
    Calcula colunas derivadas: Área em mm² e % de Fechamento da Ferida por (Grupo, Poço)
    em relação ao menor Tempo (h) informado para aquele poço (T0).
    """
    df = df_editado.copy()
    for col_txt in ["Arquivo", "Grupo / Tratamento", "Poço / Réplica", "Observações"]:
        if col_txt not in df.columns:
            df[col_txt] = ""
        df[col_txt] = df[col_txt].fillna("").astype(str).str.strip()

    df["Tempo (h)"] = pd.to_numeric(df.get("Tempo (h)"), errors="coerce")
    df["Área da Ferida (µm²)"] = pd.to_numeric(df.get("Área da Ferida (µm²)"), errors="coerce")
    df["Área da Ferida (mm²)"] = (df["Área da Ferida (µm²)"] / 1_000_000.0).round(4)
    df["Fechamento (%)"] = np.nan

    mascara_valida = df["Tempo (h)"].notna() & df["Área da Ferida (µm²)"].notna()
    if mascara_valida.any():
        df_val = df.loc[mascara_valida]
        for (_, _), grupo_idx in df_val.groupby(["Grupo / Tratamento", "Poço / Réplica"]).groups.items():
            sub = df.loc[grupo_idx]
            t_min = sub["Tempo (h)"].min()
            area_t0 = sub.loc[sub["Tempo (h)"] == t_min, "Área da Ferida (µm²)"].mean()
            if pd.notna(area_t0) and area_t0 > 0:
                fechamento = ((area_t0 - sub["Área da Ferida (µm²)"]) / area_t0) * 100.0
                df.loc[grupo_idx, "Fechamento (%)"] = fechamento.round(2)

    colunas_ordenadas = [
        "Arquivo",
        "Grupo / Tratamento",
        "Poço / Réplica",
        "Tempo (h)",
        "Área da Ferida (µm²)",
        "Área da Ferida (mm²)",
        "Fechamento (%)",
        "Observações",
    ]
    return df[colunas_ordenadas]


def gerar_resumo_por_grupo(df_calculado):
    """Gera resumo estatístico (Média, DP e EPM) agrupado por Grupo / Tratamento e Tempo (h)."""
    df_validos = df_calculado[
        (df_calculado["Grupo / Tratamento"] != "")
        & df_calculado["Tempo (h)"].notna()
        & df_calculado["Área da Ferida (µm²)"].notna()
    ].copy()

    if df_validos.empty:
        return pd.DataFrame()

    resumo = (
        df_validos.groupby(["Grupo / Tratamento", "Tempo (h)"], as_index=False)
        .agg(
            N=("Área da Ferida (µm²)", "count"),
            Media_Area_um2=("Área da Ferida (µm²)", "mean"),
            DP_Area_um2=("Área da Ferida (µm²)", "std"),
            Media_Fechamento_pct=("Fechamento (%)", "mean"),
            DP_Fechamento_pct=("Fechamento (%)", "std"),
        )
        .sort_values(["Grupo / Tratamento", "Tempo (h)"])
    )
    resumo["EPM_Fechamento_pct"] = resumo["DP_Fechamento_pct"] / np.sqrt(resumo["N"])
    resumo = resumo.rename(columns={
        "Media_Area_um2": "Média Área (µm²)",
        "DP_Area_um2": "DP Área (µm²)",
        "Media_Fechamento_pct": "Média Fechamento (%)",
        "DP_Fechamento_pct": "DP Fechamento (%)",
        "EPM_Fechamento_pct": "EPM Fechamento (%)",
    })
    return resumo.round(2)


def estilizar_planilha_openpyxl(ws):
    """Aplica formatação limpa de cabeçalho, bordas e largura automática nas colunas do Excel."""
    fill_header = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    font_header = Font(color="FFFFFF", bold=True)
    alinhamento_header = Alignment(horizontal="center", vertical="center", wrap_text=True)
    borda_fina = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )

    ws.freeze_panes = "A2"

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
        ws.column_dimensions[letra].width = min(max(max_len + 4, 14), 45)


def exportar_para_excel(df_calculado, df_resumo):
    """Gera o arquivo Excel (.xlsx) em memória com abas formatadas."""
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_calculado.to_excel(writer, index=False, sheet_name="Resultados_Ensaio")
        estilizar_planilha_openpyxl(writer.sheets["Resultados_Ensaio"])

        if not df_resumo.empty:
            df_resumo.to_excel(writer, index=False, sheet_name="Resumo_Por_Grupo")
            estilizar_planilha_openpyxl(writer.sheets["Resumo_Por_Grupo"])

    buffer.seek(0)
    return buffer.getvalue()

# Configuração da página
st.set_page_config(page_title="WoundHeal-AI Pro", layout="wide")

# Branding LATOX
st.title("🐍 LATOX_IA: WoundHeal analyse")
st.markdown("Ferramenta do projeto LATOX para automatizar as análises. Faça upload, ajuste a sensibilidade ou desenhe a área manualmente quando necessário.")

# Menu lateral
st.sidebar.header("Configurações do Ensaio")
escala = st.sidebar.number_input("Escala (pixels por µm)", value=0.5, step=0.1)

arquivos_upados = st.file_uploader("Selecione as fotos (Ordem cronológica)", type=['png', 'jpg', 'jpeg', 'tif'], accept_multiple_files=True)

if arquivos_upados:
    st.success(f"{len(arquivos_upados)} imagens carregadas. Iniciando processamento otimizado...")
    resultados = []
    aba_imagens, aba_resultados = st.tabs(["Visualização e Ajustes", "Tabela de Resultados"])
    
    with aba_imagens:
        for arquivo in arquivos_upados:
            with st.container():
                st.subheader(f"Arquivo: {arquivo.name}")
                
                # Escolha do método POR IMAGEM
                modo = st.radio(
                    "Método para esta imagem:",
                    ["Automático (Textura/Bordas)", "Automático (Intensidade)", "✍️ Desenho Manual (Polígono)"],
                    key=f"modo_{arquivo.name}",
                    horizontal=True
                )
                
                # OTIMIZAÇÃO DE MEMÓRIA: Carregamento com redimensionamento inteligente
                imagem_pil_original = Image.open(arquivo).convert('L')
                orig_w_real, orig_h_real = imagem_pil_original.size
                
                max_dim = 1000 # Limite de segurança para evitar estouro de RAM
                fator_redim = 1.0
                
                if orig_w_real > max_dim or orig_h_real > max_dim:
                    if orig_w_real > orig_h_real:
                        novo_w = max_dim
                        novo_h = int(orig_h_real * (max_dim / orig_w_real))
                        fator_redim = max_dim / orig_w_real
                    else:
                        novo_h = max_dim
                        novo_w = int(orig_w_real * (max_dim / orig_h_real))
                        fator_redim = max_dim / orig_h_real
                        
                    imagem_pil = imagem_pil_original.resize((novo_w, novo_h), Image.Resampling.LANCZOS)
                else:
                    imagem_pil = imagem_pil_original

                img_array = np.array(imagem_pil)
                orig_h, orig_w = img_array.shape[:2]
                
                area_um2 = 0
                
                if "Desenho Manual" in modo:
                    st.info("🔹 **Como usar:** Clique nas bordas da ferida para criar os pontos do polígono. Dê um **duplo-clique** no último ponto para fechar o desenho da área.")
                    
                    canvas_w = 800
                    canvas_h = int(orig_h * (canvas_w / orig_w))
                    
                    # Fundo para o canvas usando a imagem otimizada
                    imagem_fundo = Image.fromarray(img_array).convert('RGB')
                    
                    canvas_result = st_canvas(
                        fill_color="rgba(255, 0, 0, 0.4)",
                        stroke_width=2,
                        stroke_color="#FF0000",
                        background_image=imagem_fundo,
                        update_streamlit=True,
                        height=canvas_h,
                        width=canvas_w,
                        drawing_mode="polygon",
                        key=f"canvas_{arquivo.name}",
                    )
                    
                    if canvas_result.image_data is not None:
                        mascara_desenho = canvas_result.image_data[:, :, 3] > 0
                        area_canvas_pixels = np.sum(mascara_desenho)
                        
                        # Compensação matemática: Canvas -> Imagem Otimizada -> Escala Real
                        fator_escala_canvas = (orig_w / canvas_w) ** 2
                        area_pixels_img_otimizada = area_canvas_pixels * fator_escala_canvas
                        area_um2 = area_pixels_img_otimizada * (1 / (escala * fator_redim))**2
                    
                    if area_um2 > 0:
                        st.success(f"Área Desenhada Identificada: {area_um2:.2f} µm²")

                else:
                    # MÉTODOS AUTOMÁTICOS
                    limiar_manual = st.slider(
                        "Ajuste Fino da IA", 
                        min_value=0, max_value=255, value=0, 
                        help="0 = Automático. Use para guiar a IA se ela errar um pouco a borda.",
                        key=f"slider_{arquivo.name}" 
                    )
                    
                    # 1. Máscara Microscópio (Filtro de vinheta)
                    img_blur_forte = cv2.GaussianBlur(img_array, (31, 31), 0)
                    _, mascara_campo = cv2.threshold(img_blur_forte, 40, 255, cv2.THRESH_BINARY)
                    contornos_campo, _ = cv2.findContours(mascara_campo, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    mascara_campo_limpo = np.zeros_like(img_array)
                    if contornos_campo:
                        maior_campo = max(contornos_campo, key=cv2.contourArea)
                        cv2.drawContours(mascara_campo_limpo, [maior_campo], -1, 255, thickness=cv2.FILLED)
                        kernel_encolher = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (50, 50))
                        mascara_campo_limpo = cv2.erode(mascara_campo_limpo, kernel_encolher, iterations=1)
                    
                    # 2. IA de Detecção
                    img_blur_celulas = cv2.GaussianBlur(img_array, (5, 5), 0)
                    
                    if "Textura" in modo:
                        limiar_inf = limiar_manual if limiar_manual > 0 else 15
                        bordas = cv2.Canny(img_blur_celulas, limiar_inf, limiar_inf * 3)
                        kernel_textura = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
                        massa_celulas = cv2.dilate(bordas, kernel_textura, iterations=2)
                        massa_celulas = cv2.morphologyEx(massa_celulas, cv2.MORPH_CLOSE, kernel_textura, iterations=2)
                        mascara_ferida = cv2.bitwise_not(massa_celulas)
                    else:
                        if limiar_manual == 0:
                            _, threshold = cv2.threshold(img_blur_celulas, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                        else:
                            _, threshold = cv2.threshold(img_blur_celulas, limiar_manual, 255, cv2.THRESH_BINARY)
                        kernel_morf = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
                        fechamento = cv2.morphologyEx(threshold, cv2.MORPH_CLOSE, kernel_morf, iterations=3)
                        mascara_ferida = cv2.bitwise_not(fechamento)
                    
                    # 3. Cruzamento e Cálculo de Área com fator de correção
                    mascara_ferida_final = cv2.bitwise_and(mascara_ferida, mascara_campo_limpo)
                    contornos, _ = cv2.findContours(mascara_ferida_final, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    img_colorida = cv2.cvtColor(img_array, cv2.COLOR_GRAY2RGB)
                    
                    if contornos:
                        maior_contorno = max(contornos, key=cv2.contourArea)
                        area_pixels_otimizada = cv2.contourArea(maior_contorno)
                        # Cálculo final corrigido pela escala e pelo fator de redimensionamento
                        area_um2 = area_pixels_otimizada * (1 / (escala * fator_redim))**2 
                        cv2.drawContours(img_colorida, [maior_contorno], -1, (255, 0, 0), 3)
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.image(img_array, caption="Original (Otimizada)", use_column_width=True)
                    with col2:
                        st.image(img_colorida, caption=f"Área Identificada: {area_um2:.2f} µm²", use_column_width=True)
                
                resultados.append({'Arquivo': arquivo.name, 'Área da Ferida (µm²)': round(area_um2, 2)})
                
                # Limpeza agressiva de memória após cada imagem processada
                del imagem_pil_original, imagem_pil, img_array
                gc.collect()
                
                st.divider()

    with aba_resultados:
        sincronizar_tabela_ensaio(resultados)

        col_titulo, col_reset = st.columns([4, 1])
        with col_titulo:
            st.subheader("Tabela Editável de Resultados")
            st.caption(
                "Edite diretamente as células (como no Excel), cole dados com Ctrl+V ou adicione/exclua linhas. "
                "Ao informar **Tempo (h)** (e opcionalmente **Grupo** e **Poço**), a **% de Fechamento** é calculada automaticamente."
            )
        with col_reset:
            st.write("")
            if st.button("🔄 Restaurar Tabela"):
                st.session_state.pop("df_base_editor", None)
                st.session_state.pop("ultimo_df_editado", None)
                st.session_state.pop("mapa_areas_anterior", None)
                sincronizar_tabela_ensaio(resultados)
                st.session_state["editor_version"] = st.session_state.get("editor_version", 0) + 1
                st.rerun()

        df_editado = st.data_editor(
            st.session_state["df_base_editor"],
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            key=f"editor_resultados_{st.session_state.get('editor_version', 0)}",
            column_config={
                "Arquivo": st.column_config.TextColumn(
                    "Arquivo",
                    help="Nome da imagem original (ou identificação manual).",
                ),
                "Grupo / Tratamento": st.column_config.TextColumn(
                    "Grupo / Tratamento",
                    help="Ex.: Controle, Peçonha 10 µg/mL, Toxina 5 µg/mL",
                ),
                "Poço / Réplica": st.column_config.TextColumn(
                    "Poço / Réplica",
                    help="Ex.: A1, A2, A3 ou Réplica 1",
                ),
                "Tempo (h)": st.column_config.NumberColumn(
                    "Tempo (h)",
                    help="Tempo de incubação em horas (ex.: 0, 6, 12, 24).",
                    min_value=0.0,
                    step=1.0,
                    format="%.1f",
                ),
                "Área da Ferida (µm²)": st.column_config.NumberColumn(
                    "Área da Ferida (µm²)",
                    help="Área calculada automaticamente (editável caso deseje ajustar manualmente).",
                    min_value=0.0,
                    format="%.2f",
                ),
                "Observações": st.column_config.TextColumn(
                    "Observações",
                    help="Anotações opcionais sobre o poço ou a imagem.",
                ),
            },
        )
        st.session_state["ultimo_df_editado"] = df_editado.copy()

        df_calculado = calcular_metricas_ensaio(df_editado)
        df_resumo = gerar_resumo_por_grupo(df_calculado)

        with st.expander("Prévia da Planilha Final (com Área em mm² e % de Fechamento)", expanded=True):
            st.dataframe(df_calculado, use_container_width=True, hide_index=True)

        if not df_resumo.empty:
            st.subheader("Resumo Estatístico por Grupo e Tempo")
            st.dataframe(df_resumo, use_container_width=True, hide_index=True)

        col_dl_xlsx, col_dl_csv = st.columns(2)
        with col_dl_xlsx:
            if OPENPYXL_DISPONIVEL:
                arquivo_excel = exportar_para_excel(df_calculado, df_resumo)
                st.download_button(
                    label="📥 Baixar Planilha Excel (.xlsx)",
                    data=arquivo_excel,
                    file_name="resultados_latox.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )
            else:
                st.warning("Instale o pacote `openpyxl` (`pip install openpyxl`) para habilitar o download em `.xlsx`.")

        with col_dl_csv:
            csv_ptbr = df_calculado.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")
            st.download_button(
                label="📄 Baixar CSV (Excel PT-BR)",
                data=csv_ptbr,
                file_name="resultados_latox.csv",
                mime="text/csv",
                use_container_width=True,
            )
else:
    for chave_estado in ("df_base_editor", "ultimo_df_editado", "mapa_areas_anterior"):
        st.session_state.pop(chave_estado, None)
    st.info("Aguardando o upload das imagens...")
