# DigiSearch — Base de Erros Digifarma

Sistema colaborativo de busca e gestão de erros para técnicos Digifarma.

## 🚀 Deploy no Vercel (passo a passo)

### 1. Criar repositório no GitHub
1. Acesse [github.com](https://github.com) → **New repository**
2. Nome: `digisearch` → **Create repository**

### 2. Subir os arquivos
```bash
git init
git add .
git commit -m "DigiSearch v1"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/digisearch.git
git push -u origin main
```

### 3. Deploy no Vercel
1. Acesse [vercel.com](https://vercel.com) → **New Project**
2. Importe o repositório `digisearch`
3. Clique em **Deploy** — sem configurações extras

---

## 🖥️ Rodar localmente (Windows)
```
Duplo clique em: iniciar.bat
```
Ou via terminal:
```bash
pip install flask werkzeug
python app.py
```
Abre automaticamente em http://localhost:5199

---

## 🔑 Acesso
| Login | Senha | Perfil |
|-------|-------|--------|
| `admin` | `f@rmacia147852` | Administrador |

Novos técnicos criam conta pela tela de login → **"Criar acesso"**.
O login é gerado automaticamente como `nome.sobrenome`.

---

## 📁 Estrutura do projeto
```
digisearch/
├── app.py            ← Backend Flask completo
├── vercel.json       ← Configuração Vercel
├── requirements.txt  ← Dependências Python
├── iniciar.bat       ← Atalho para rodar no Windows
├── README.md
└── ui/
    └── index.html    ← Frontend completo
```
