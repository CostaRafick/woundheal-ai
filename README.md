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
- **Detecção automática e ajuste manual:** modos **Textura/Bordas**, **Intensidade** (com filtro ocular para microscópios) e **Desenho Manual por Polígono**.
- **Organização estilo Photoshop:** agrupe fotos em pastas (`Ctrl+G`), desagrupe (`Ctrl+Shift+G`), arraste e solte, renomeie com **duplo-clique** e valide cada poço com o **checklist Análise OK**.
- **Desfazer e Refazer completos:** histórico com `Ctrl+Z` e `Ctrl+Y`.
- **Tabela editável + Excel:** edição direta de células, cópia/cola estilo Excel (`Ctrl+C`/`Ctrl+V`), preenchimento em lote e exportação para **Excel (`.xlsx`)** e **CSV (PT-BR)**.
- **Sessões portáteis (`.latox`):** salve todo o ensaio (fotos, grupos, ajustes e tabela) em um único arquivo para continuar depois ou enviar para colegas.
- **Modo Claro e Modo Escuro** com interruptor deslizante + **tutorial interativo** no primeiro acesso.

---

## Como publicar uma nova atualização (e notificar todos os usuários)

1. Atualize o código no repositório (por exemplo, altere `APP_VERSION` em `woundheal_core.py` para `"1.1.0"`).
2. No GitHub, acesse a aba **Actions** → **Publicar Versão (Windows, macOS e Linux)** → **Run workflow**.
3. Informe o número da nova versão (ex.: `1.1.0`) e um breve resumo das novidades, depois clique em **Run workflow**.

O GitHub compilará automaticamente os aplicativos para **Windows, macOS e Linux** e publicará a nova Release. Na próxima vez que qualquer pessoa abrir o aplicativo, o pop-up de atualização aparecerá automaticamente!

*(Alternativamente, você também pode publicar criando e enviando uma tag Git, como `git tag v1.1.0 && git push origin v1.1.0`.)*

---

## Executar pelo código-fonte (desenvolvimento)

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements_desktop.txt
python app_desktop.py
```

Para gerar o executável manualmente na sua máquina:

```bash
python build_exe.py
```
