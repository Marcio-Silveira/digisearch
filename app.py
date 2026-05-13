"""
DigiSearch — app.py
Flask único para Vercel (sem pasta api/)
O HTML do frontend é servido inline para evitar problemas de rota estática.
"""
import os, json, sqlite3, hashlib, threading
from datetime import datetime
from flask import Flask, jsonify, request, session, Response

app = Flask(__name__)
app.secret_key = 'digisearch-prod-xK9mQ2pL-2024'

DB_PATH = '/tmp/digisearch.db'

# ── Helpers ────────────────────────────────────────────────────────────────────
def hp(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def cu():
    return session.get('user')

def need_login():
    if not cu():
        return jsonify({'erro': 'não autenticado'}), 401

def is_admin():
    return cu() and cu().get('role') == 'admin'

# ── Init DB ────────────────────────────────────────────────────────────────────
_ready = False
_lock  = threading.Lock()

def init_db():
    global _ready
    with _lock:
        if _ready and os.path.exists(DB_PATH):
            return
        conn = get_db()
        c = conn.cursor()

        c.execute('''CREATE TABLE IF NOT EXISTS usuarios (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            nome       TEXT NOT NULL,
            login      TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL,
            role       TEXT DEFAULT 'tecnico',
            ativo      INTEGER DEFAULT 1,
            criado_em  TEXT DEFAULT (datetime('now','localtime'))
        )''')

        c.execute('''CREATE TABLE IF NOT EXISTS categorias (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            nome  TEXT NOT NULL UNIQUE,
            icone TEXT DEFAULT '📁'
        )''')

        c.execute('''CREATE TABLE IF NOT EXISTS erros (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo        TEXT NOT NULL,
            mensagem      TEXT,
            descricao     TEXT,
            categoria_id  INTEGER REFERENCES categorias(id),
            tags          TEXT DEFAULT '[]',
            nivel         TEXT DEFAULT 'medio',
            passos        TEXT DEFAULT '[]',
            queries_sql   TEXT DEFAULT '[]',
            notas         TEXT,
            autor_id      INTEGER REFERENCES usuarios(id),
            editado_por   INTEGER REFERENCES usuarios(id),
            editado_em    TEXT,
            status        TEXT DEFAULT 'ativo',
            criado_em     TEXT DEFAULT (datetime('now','localtime')),
            atualizado_em TEXT DEFAULT (datetime('now','localtime'))
        )''')

        c.execute('''CREATE TABLE IF NOT EXISTS votos (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            erro_id    INTEGER REFERENCES erros(id) ON DELETE CASCADE,
            usuario_id INTEGER REFERENCES usuarios(id),
            tipo       TEXT CHECK(tipo IN ('util','nao_util')),
            UNIQUE(erro_id, usuario_id)
        )''')

        c.execute('''CREATE TABLE IF NOT EXISTS comentarios (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            erro_id   INTEGER REFERENCES erros(id) ON DELETE CASCADE,
            autor_id  INTEGER REFERENCES usuarios(id),
            texto     TEXT NOT NULL,
            criado_em TEXT DEFAULT (datetime('now','localtime'))
        )''')

        # Admin
        c.execute("INSERT OR IGNORE INTO usuarios(nome,login,senha_hash,role) VALUES(?,?,?,?)",
                  ('Administrador', 'admin', hp('f@rmacia147852'), 'admin'))

        # Categorias
        for nome, icone in [
            ('Atendimento','🎧'),('Banco de Dados','🗄️'),('Balanço / Estoque','📦'),
            ('Caixa','🖥️'),('Cadastros','📝'),('Certificado Digital','🔐'),
            ('Contingência','🚨'),('Fiscal / Emissão','🧾'),('Instalação / Terminal','⚙️'),
            ('Multiempresa','🏢'),('NF-e','📄'),('PBMs / Convênios','💊'),
            ('Relatórios','📊'),('SNGPC / Controlados','🏛️'),('SPED','📑'),
            ('VPN / Rede','🔒'),('Windows / Hardware','🖱️'),('Outros','🔧'),
        ]:
            c.execute("INSERT OR IGNORE INTO categorias(nome,icone) VALUES(?,?)", (nome, icone))

        admin_id = c.execute("SELECT id FROM usuarios WHERE login='admin'").fetchone()['id']

        if c.execute("SELECT COUNT(*) FROM erros").fetchone()[0] == 0:
            for e in _seed():
                cat = c.execute("SELECT id FROM categorias WHERE nome=?", (e['cat'],)).fetchone()
                c.execute('''INSERT INTO erros(titulo,mensagem,descricao,categoria_id,tags,nivel,passos,queries_sql,notas,autor_id)
                    VALUES(?,?,?,?,?,?,?,?,?,?)''', (
                    e['titulo'], e.get('msg',''), e.get('desc',''),
                    cat['id'] if cat else None,
                    json.dumps(e.get('tags',[])), e.get('nivel','medio'),
                    json.dumps(e.get('passos',[])), json.dumps(e.get('sql',[])),
                    e.get('notas',''), admin_id
                ))

        conn.commit()
        conn.close()
        _ready = True

def _seed():
    return [
        {'titulo':'Como acionar o suporte técnico','msg':'','desc':'Canais para abertura de atendimento Digifarma.','cat':'Atendimento','tags':['suporte','chat','whatsapp'],'nivel':'baixo','passos':['Digifarma: Utilitários → Telesuporte → CHAT ONLINE','WhatsApp: (31) 98865-6156','Site: digifarma.com.br/areacliente → CNPJ + e-mail → CHAT ONLINE'],'sql':[],'notas':''},
        {'titulo':'Requisitos para terminais Digifarma','msg':'','desc':'Configuração mínima recomendada para terminais.','cat':'Windows / Hardware','tags':['requisitos','hardware','terminal'],'nivel':'baixo','passos':['Processador: Intel Core i3 ou superior','RAM: mínimo 4 GB','SSD 120 GB e/ou HD 500 GB','Manter Windows atualizado'],'sql':[],'notas':''},
        {'titulo':'Configurações recomendadas para servidores','msg':'','desc':'Especificações ideais para servidores Digifarma.','cat':'Windows / Hardware','tags':['servidor','hardware','requisitos'],'nivel':'baixo','passos':['Processador: Intel Core i5 ou superior','RAM: 8 GB','SSD 240 GB + HD 500 GB ou 1 TB','Windows 10 atualizado'],'sql':[],'notas':''},
        {'titulo':'Balanço com loja aberta','msg':'','desc':'Contagem de estoque sem interromper as vendas.','cat':'Balanço / Estoque','tags':['balanço','loja aberta','sessão'],'nivel':'baixo','passos':['Estoque → Balanço com loja aberta','Definir filtros → Concluir para abrir sessão','Realizar contagem (saldo ainda não alterado)','Aba Sessões → executar conclusão para ajustar saldo'],'sql':[],'notas':'Saldo só é atualizado ao concluir na aba Sessões.'},
        {'titulo':'Balanço com loja fechada','msg':'','desc':'Contagem zerando estoque antes.','cat':'Balanço / Estoque','tags':['balanço','loja fechada','zerar'],'nivel':'baixo','passos':['Estoque → Preparar para Balanço → Apenas Zerar Estoque','Selecionar categorias → Concluir','Registrar novo saldo via F7, Leitor Remoto ou app Móvel','Controlados: finalizar inventário Anvisa antes de zerar'],'sql':[],'notas':'Notificar Vigilância Sanitária para balanço de controlados.'},
        {'titulo':'Produto inativo não aparece no F7','msg':'','desc':'Produto desativado não aparece na pesquisa.','cat':'Cadastros','tags':['produto','inativo','F7'],'nivel':'baixo','passos':['Cadastros → Produtos → Procurar (binóculo)','Filtrar por Código de Barras','Abrir cadastro → habilitar "Produto Ativo"'],'sql':[],'notas':''},
        {'titulo':'Configurar certificado digital no Digifarma','msg':'','desc':'Configuração de certificado A1 ou A3.','cat':'Certificado Digital','tags':['certificado','nfce','A1','A3'],'nivel':'medio','passos':['Utilitários → NFC-e → Configurar → Certificado → selecionar → Salvar','Emissor NF-e: Configurações → Certificado → selecionar → Retornar'],'sql':[],'notas':'Para A3 (token): técnico local deve instalar o dispositivo antes.'},
        {'titulo':'Digifarma Móvel não abre no celular','msg':'App Digifarma Móvel não conecta','desc':'Problema com integrador Sadi ou rede Wi-Fi.','cat':'Outros','tags':['digifarma móvel','sadi','wifi','app'],'nivel':'medio','passos':['Verificar integrador Sadi no servidor → Reiniciar','Checar se celular está na mesma Wi-Fi (desligar dados móveis)','Reiniciar o app','Acesso externo: ativar VPN Sadi ou OpenVPN'],'sql':[],'notas':''},
        {'titulo':'Entrada de produto sem código de barras (SEM GTIN)','msg':'SEM GTIN','desc':'Produto sem GTIN na entrada de NF-e.','cat':'NF-e','tags':['gtin','código de barras','entrada'],'nivel':'medio','passos':['Cadastrar produto com código temporário em Cadastros → Produtos','Estoque → NF-e → Entradas','Se aparecer "SEM GTIN": apagar e inserir o código cadastrado'],'sql':[],'notas':'Confirmar código definitivo com o fornecedor.'},
        {'titulo':'DEADLOCK — 2 processos no mesmo canal','msg':'DEADLOCK','desc':'Dois processos acessando o mesmo recurso no banco Firebird.','cat':'Banco de Dados','tags':['deadlock','firebird','travamento'],'nivel':'critico','passos':['Encerrar TODOS os Digifarma no servidor e terminais','Acessar Digifarma\\dados\\Passos.exe','Bloquear os terminais','Executar a liberação','Solicitar ZERAGEM antes de abrir os terminais'],'sql':[],'notas':'Solicitar zeragem antes de liberar os terminais.'},
        {'titulo':'ERRO 008 — Licença Expirada','msg':'ERRO 008 - Licença expirada','desc':'Cliente com débitos ativos bloqueando a licença.','cat':'Outros','tags':['erro 008','licença','débito'],'nivel':'medio','passos':['Enviar mensagem padrão — cliente deve contatar o Administrativo'],'sql':[],'notas':'Pendência financeira. Não resolver tecnicamente.'},
        {'titulo':'Fechamento de caixa — não habilitado fechar','msg':'Caixa não habilitado para fechar','desc':'Possível erro em pré-venda impedindo fechamento.','cat':'Caixa','tags':['caixa','fechamento','pre-venda'],'nivel':'alto','passos':['Verificar pré-venda — pegar número e data','Verificar na cab_vendas → consultar caixa_id','Executar UPDATE no caixa_id'],'sql':["SELECT * FROM cab_vendas WHERE venda_nota_id = <ID>;","SELECT * FROM caixas WHERE caixa_id = <ID> AND caixa_data BETWEEN '<INI>' AND '<FIM>';","UPDATE caixas SET <campo> = <valor> WHERE caixa_id = <ID>;"],'notas':''},
        {'titulo':'Certificado A3 populando como A1 — contingência','msg':'Erro no certificado — gerando contingência','desc':'A3 sendo reconhecido como A1 na tabela certificados.','cat':'Certificado Digital','tags':['certificado','a3','a1','contingência','token'],'nivel':'alto','passos':['Consultar tabela certificados — verificar data de vencimento (confirmar A3)','Deletar o registro incorreto','Abrir Digifarma — deve aparecer login do token A3'],'sql':['SELECT * FROM certificados;','DELETE FROM certificados WHERE certificado_id = <ID>;'],'notas':'Verificar data de vencimento antes de deletar.'},
        {'titulo':'Contingência — Código de tributação vazio','msg':'Erro: código de tributação vazio','desc':'Itens sem cod_tributacao impedindo envio da contingência.','cat':'Contingência','tags':['contingência','tributação','cod_tributacao','item_vendas'],'nivel':'critico','passos':['Identificar período com problema','Ajustar datas no query antes de executar','Executar UPDATE','Verificar se contingência prossegue'],'sql':["-- !! AJUSTE AS DATAS ANTES DE EXECUTAR !!\nUPDATE item_vendas iv\nSET iv.cod_tributacao = (\n  SELECT t.cod_tributacao FROM tributacoes t\n  WHERE t.tributacao_id = (\n    SELECT p.tributacao_id FROM produtos p WHERE p.produto_id = iv.produto_id\n  )\n)\nWHERE iv.venda_nota_id IN (\n  SELECT DISTINCT cv.venda_nota_id FROM item_vendas iv\n  INNER JOIN cab_vendas cv ON cv.venda_nota_id = iv.venda_nota_id\n  WHERE cv.venda_data_hora BETWEEN '2026-03-01 00:00:00' AND '2026-03-31 23:59:59'\n  AND (iv.cod_tributacao IS NULL OR iv.cod_tributacao = '')\n);"],'notas':'Alterar datas do WHERE para o período correto.'},
        {'titulo':'Contingência — Chave de acesso duplicada','msg':'Erro: chave de acesso duplicada','desc':'Venda com status duplicado na tabela NFCE.','cat':'Contingência','tags':['contingência','chave acesso','duplicada','nfce'],'nivel':'critico','passos':['Detectar venda com status "T" na tabela NFCE','Verificar no F3 pelo NF_ID','Deletar registro duplicado','Se venda antiga: alterar data para o mês atual','Rodar Ajuste NFCe (Aplicativos)','Abrir contingência e enviar','Se não gerar status: UPDATE config_nfce e rodar Ajuste novamente'],'sql':["SELECT * FROM nfce WHERE status = 'T' AND nf_id = <ID>;","DELETE FROM nfce WHERE nf_id = <ID> AND status = 'T';","UPDATE config_nfce SET inserindo_venda = 'N';"],'notas':'Após UPDATE config_nfce, rodar Ajuste NFCe novamente.'},
        {'titulo':'Digifarma agachado no terminal','msg':'Digifarma agachado (terminal)','desc':'Terminal com banco corrompido — rodar Passos e renomear FDB.','cat':'Instalação / Terminal','tags':['agachado','terminal','passos','fdb','digihealth'],'nivel':'critico','passos':['Opcional: deletar webdigi e webversao','Rodar Passos de 1 a 5 (bloquear e backup antes)','Após Passo 5: será criado NOVO.FDB','Renomear Digifarma6.FDB → Digifarma6-antespassos.FDB','Renomear NOVO.FDB → Digifarma6.FDB','Rodar Validar e DigiHealth','Desbloquear terminais'],'sql':[],'notas':'Sempre fazer backup antes de renomear FDB.'},
        {'titulo':'NFC-e rejeitada — cStat 539 Certificado Vencido','msg':'Rejeição: 539 - Certificado Transmissor Data Validade','desc':'Certificado digital fora da validade.','cat':'Fiscal / Emissão','tags':['certificado','539','nfce','rejeição','validade'],'nivel':'critico','passos':['Verificar "Válido até" no certificado Windows','Adquirir novo certificado','Digifarma: Configurações → Certificado Digital → importar .pfx','Testar em homologação antes de produção'],'sql':[],'notas':''},
        {'titulo':'Nota Fiscal de Devolução','msg':'','desc':'Processo para emissão de NF-e de devolução.','cat':'NF-e','tags':['nfe','devolução','xml','cfop'],'nivel':'medio','passos':['Verificar se cliente possui XML da nota de entrada','Estoque → NF-e → Painel NFe → Devolução','Importar XML → CFOP → Gerar','Estoque → NF-e → Saídas → Listar → Gerar → Transmitir'],'sql':[],'notas':''},
        {'titulo':'Nota Fiscal Complementar','msg':'','desc':'Emissão de NF-e complementar — questionar cliente antes.','cat':'NF-e','tags':['nfe','complementar','icms','cfop'],'nivel':'medio','passos':['Questionar: 1) Qual venda? 2) O que complementar? 3) Todos itens ou "NF COMPLEMENTAR (vlr 0,01)"? 4) CFOP? 5) Info adicional?','Estoque → Notas Fiscais','cab_notas: filtrar → alterar valor_ICMS e base_ICMS','item_notas: filtrar pelo cab_nota_id → alterar item_notas_ICMS'],'sql':["SELECT * FROM cab_notas WHERE numero_nota = '<NUM>';","UPDATE cab_notas SET valor_icms = <V>, base_icms = <B> WHERE cab_nota_id = <ID>;","UPDATE item_notas SET item_notas_icms = <V> WHERE cab_nota_id = <ID>;"],'notas':'Uma NF por venda — SEFAZ não permite mais de um cupom por NF.'},
        {'titulo':'Erro cabeçalho entrada de nota — colunas decimais','msg':'Erro ao importar NF-e / campos decimais não encontrados','desc':'Tabelas ITEM_NOTAS e CAB_NOTAS desatualizadas sem colunas decimais.','cat':'NF-e','tags':['item_notas','cab_notas','decimal','alter table'],'nivel':'critico','passos':['Executar script ALTER TABLE para ITEM_NOTAS','Executar script ALTER TABLE para CAB_NOTAS','Executar script final: ADD NITEM e INSERT CONFIG_NFE','Rodar linha por linha, deletando após executar','COMMIT WORK e testar entrada'],'sql':["set term^;\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_QUANT_DEC NUMERIC(11,4);^\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_PRCOMPRA_DEC NUMERIC(11,4);^\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_DESCONTO_DEC NUMERIC(6,4);^\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_ICMS_DEC NUMERIC(6,4);^\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_IPI_DEC NUMERIC(6,4);^\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_VLR_ICMS_DEC NUMERIC(13,2);^\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_VLR_IPI_DEC NUMERIC(13,2);^\nALTER TABLE ITEM_NOTAS ADD SALDO_ANTERIOR_DEC NUMERIC(13,2);^\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_BASE_ICMS_DEC NUMERIC(13,2);^\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_BASE_ICMS_ST_DEC NUMERIC(13,2);^\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_VALOR_ICMS_ST_DEC NUMERIC(13,2);^\nALTER TABLE ITEM_NOTAS ADD ITEM_NOTAS_ISENTO_ICMS_DEC NUMERIC(13,2);^\nALTER TABLE ITEM_NOTAS ADD RATEIO_DEC NUMERIC(13,2);^\nALTER TABLE ITEM_NOTAS ADD PMC_DEC NUMERIC(13,2);^\nALTER TABLE ITEM_NOTAS ADD REDUCAO_ICMS_DEC NUMERIC(6,4);^\nALTER TABLE ITEM_NOTAS ADD PIS_DEC NUMERIC(13,2);^\nALTER TABLE ITEM_NOTAS ADD COFINS_DEC NUMERIC(13,2);^","set term^;\nALTER TABLE CAB_NOTAS ADD VALOR_TOTAL_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD BASE_ICMS_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD VALOR_ICMS_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD ISENTO_ICMS_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD OUTROS_ICMS_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD ALIQUOTA_ICMS_DEC NUMERIC(6,4);^\nALTER TABLE CAB_NOTAS ADD VALOR_IPI_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD ISENTO_IPI_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD OUTROS_IPI_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD BASE_ICMS_ST_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD FRETE_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD SEGURO_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD OUTRAS_DESPESAS_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD ICMS_RETIDO_ST_DEC NUMERIC(13,2);^\nALTER TABLE CAB_NOTAS ADD DESCONTO_DEC NUMERIC(13,2);^","set term^;\nALTER TABLE ITEM_NOTAS ADD NITEM INTEGER;^\nALTER TABLE ITEM_NOTAS ALTER COLUMN NITEM POSITION 3;^\nINSERT INTO CONFIG_NFE VALUES ('NFE_PASTA_DOWNLOADS','N','S','SELECAO','USAR A PASTA DE DOWNLOADS COMO PADRAO PARA ABRIR UMA NOTA');^\nINSERT INTO CONFIG_NFE VALUES ('NFE_VALIDAR_CONTROLE_LOTE','N','S','SELECAO','LANCAR LOTE APENAS NOS PRODUTOS QUE EXIGEM CONTROLE');^\nCOMMIT WORK;^"],'notas':'Rodar linha por linha deletando cada uma após executar com sucesso.'},
        {'titulo':'PBM Epharma — Token inválido','msg':'Token inválido ou usuário não autorizado','desc':'Credenciais Epharma desatualizadas.','cat':'PBMs / Convênios','tags':['epharma','token','pbm'],'nivel':'medio','passos':['Acessar portal Epharma — verificar se farmácia está ativa','Gerar novo token','Digifarma: Configurações → PBMs → Epharma → inserir token','Reiniciar e testar venda PBM'],'sql':["SELECT * FROM CONVENIOS WHERE DESCRICAO LIKE '%EPHARMA%';","SELECT * FROM CONFIG_PBM WHERE TIPO = 'EPHARMA';"],'notas':''},
        {'titulo':'Erro ao conectar banco Firebird','msg':'unavailable database / ISC ERROR CODE:335544375','desc':'Serviço Firebird não está em execução ou caminho incorreto.','cat':'Banco de Dados','tags':['firebird','conexão','ISC ERROR','335544375'],'nivel':'critico','passos':['Abrir services.msc','Localizar "Firebird Server" — verificar execução','Se parado: botão direito → Iniciar','Se não aparecer: reinstalar Firebird Guardian','Verificar caminho em Digifarma.ini'],'sql':[],'notas':'Verificar se antivírus bloqueia porta 3050.'},
        {'titulo':'Configuração de VPN para cliente','msg':'','desc':'Instalação e configuração de VPN para acesso remoto.','cat':'VPN / Rede','tags':['vpn','openvpn','tap','cliente_id'],'nivel':'medio','passos':['Verificar cliente_id: http://10.1.1.44:3000/','ME: pegar arquivo na pasta do John','Salvar .zip em C:\\install\\vpn no terminal','Executar instalador → script CLI (01 a 10)','Instalar OpenVPN → configurar e ativar','Erro TAP: buscar "TAP" no Windows e Enter','Rodar GUI em OpenVPN\\bin','Erro: copiar config auto para pasta config'],'sql':[],'notas':'Multiempresa: arquivos de configuração na pasta do John.'},
        {'titulo':'SPED — ordem de geração correta','msg':'','desc':'Ordem deve ser respeitada para evitar inconsistências.','cat':'SPED','tags':['sped','fiscal','contribuições','ordem'],'nivel':'baixo','passos':['Primeiro: gerar SPED Fiscal','Somente após: gerar SPED Contribuições'],'sql':[],'notas':'Nunca gerar Contribuições antes do Fiscal.'},
    ]

@app.before_request
def ensure_db():
    init_db()

# ── Frontend ───────────────────────────────────────────────────────────────────
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def frontend(path):
    if path.startswith('api/'):
        return jsonify({'erro': 'rota não encontrada'}), 404
    html_path = os.path.join(os.path.dirname(__file__), 'ui', 'index.html')
    with open(html_path, 'r', encoding='utf-8') as f:
        return Response(f.read(), mimetype='text/html')

# ── Auth ───────────────────────────────────────────────────────────────────────
@app.route('/api/login', methods=['POST'])
def login():
    d = request.json
    conn = get_db()
    u = conn.execute("SELECT * FROM usuarios WHERE login=? AND senha_hash=? AND ativo=1",
                     (d.get('login',''), hp(d.get('senha','')))).fetchone()
    conn.close()
    if not u:
        return jsonify({'erro': 'Login ou senha incorretos'}), 401
    session['user'] = {'id': u['id'], 'nome': u['nome'], 'login': u['login'], 'role': u['role']}
    return jsonify({'ok': True, 'user': session['user']})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'ok': True})

@app.route('/api/me')
def me():
    u = cu()
    return jsonify({'logado': bool(u), 'user': u})

@app.route('/api/registro', methods=['POST'])
def registro():
    import unicodedata, re
    d = request.json
    nome  = d.get('nome', '').strip()
    senha = d.get('senha', '').strip()
    if not nome or not senha:
        return jsonify({'erro': 'Nome e senha são obrigatórios'}), 400

    def slug(s):
        s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
        s = re.sub(r'[^a-zA-Z\s]', '', s).lower().strip()
        p = s.split()
        return f"{p[0]}.{p[-1]}" if len(p) >= 2 else (p[0] if p else 'usuario')

    login_base = slug(nome)
    conn = get_db()
    login = login_base
    suf = 1
    while conn.execute("SELECT id FROM usuarios WHERE login=?", (login,)).fetchone():
        login = f"{login_base}{suf}"
        suf += 1
    try:
        conn.execute("INSERT INTO usuarios(nome,login,senha_hash,role) VALUES(?,?,?,?)",
                     (nome, login, hp(senha), 'tecnico'))
        conn.commit()
    except Exception as e:
        conn.close()
        return jsonify({'erro': str(e)}), 500
    conn.close()
    return jsonify({'ok': True, 'login': login})

# ── Usuários ───────────────────────────────────────────────────────────────────
@app.route('/api/usuarios')
def usuarios():
    e = need_login()
    if e: return e
    if not is_admin(): return jsonify({'erro': 'sem permissão'}), 403
    conn = get_db()
    rows = conn.execute("SELECT id,nome,login,role,ativo,criado_em FROM usuarios ORDER BY nome").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/usuarios', methods=['POST'])
def criar_usuario():
    e = need_login()
    if e: return e
    if not is_admin(): return jsonify({'erro': 'sem permissão'}), 403
    d = request.json
    conn = get_db()
    try:
        conn.execute("INSERT INTO usuarios(nome,login,senha_hash,role) VALUES(?,?,?,?)",
                     (d.get('nome',''), d['login'], hp(d['senha']), d.get('role','tecnico')))
        conn.commit()
    except:
        return jsonify({'erro': 'login já existe'}), 409
    finally:
        conn.close()
    return jsonify({'ok': True})

@app.route('/api/usuarios/<int:uid>', methods=['PUT'])
def editar_usuario(uid):
    e = need_login()
    if e: return e
    if not is_admin(): return jsonify({'erro': 'sem permissão'}), 403
    d = request.json
    conn = get_db()
    if d.get('senha'):
        conn.execute("UPDATE usuarios SET nome=?,role=?,ativo=?,senha_hash=? WHERE id=?",
                     (d.get('nome',''), d.get('role','tecnico'), d.get('ativo',1), hp(d['senha']), uid))
    else:
        conn.execute("UPDATE usuarios SET nome=?,role=?,ativo=? WHERE id=?",
                     (d.get('nome',''), d.get('role','tecnico'), d.get('ativo',1), uid))
    conn.commit(); conn.close()
    return jsonify({'ok': True})

# ── Categorias ─────────────────────────────────────────────────────────────────
@app.route('/api/categorias')
def categorias():
    conn = get_db()
    rows = conn.execute('''SELECT c.id,c.nome,c.icone,COUNT(e.id) as total
        FROM categorias c LEFT JOIN erros e ON e.categoria_id=c.id AND e.status='ativo'
        GROUP BY c.id ORDER BY c.nome''').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/categorias', methods=['POST'])
def criar_categoria():
    e = need_login()
    if e: return e
    if not is_admin(): return jsonify({'erro': 'sem permissão'}), 403
    d = request.json
    conn = get_db()
    try:
        conn.execute("INSERT INTO categorias(nome,icone) VALUES(?,?)", (d['nome'], d.get('icone','📁')))
        conn.commit()
    except:
        return jsonify({'erro': 'nome já existe'}), 409
    finally:
        conn.close()
    return jsonify({'ok': True})

@app.route('/api/categorias/<int:cid>', methods=['PUT'])
def editar_categoria(cid):
    e = need_login()
    if e: return e
    if not is_admin(): return jsonify({'erro': 'sem permissão'}), 403
    d = request.json
    conn = get_db()
    conn.execute("UPDATE categorias SET nome=?,icone=? WHERE id=?", (d['nome'], d.get('icone','📁'), cid))
    conn.commit(); conn.close()
    return jsonify({'ok': True})

@app.route('/api/categorias/<int:cid>', methods=['DELETE'])
def deletar_categoria(cid):
    e = need_login()
    if e: return e
    if not is_admin(): return jsonify({'erro': 'sem permissão'}), 403
    conn = get_db()
    n = conn.execute("SELECT COUNT(*) FROM erros WHERE categoria_id=? AND status='ativo'", (cid,)).fetchone()[0]
    if n > 0:
        conn.close()
        return jsonify({'erro': 'categoria possui erros vinculados'}), 400
    conn.execute("DELETE FROM categorias WHERE id=?", (cid,))
    conn.commit(); conn.close()
    return jsonify({'ok': True})

# ── Erros ──────────────────────────────────────────────────────────────────────
@app.route('/api/erros')
def erros():
    q     = request.args.get('q', '').strip()
    cat   = request.args.get('categoria', '')
    nivel = request.args.get('nivel', '')
    conn  = get_db()
    uid   = cu()['id'] if cu() else None

    sql = '''SELECT e.id,e.titulo,e.mensagem,e.descricao,e.categoria_id,
                    c.nome as categoria_nome, c.icone as categoria_icone,
                    e.tags, e.nivel, e.atualizado_em, e.criado_em,
                    u.nome as autor_nome, e.autor_id,
                    ed.nome as editor_nome, e.editado_em,
                    (SELECT COUNT(*) FROM votos v WHERE v.erro_id=e.id AND v.tipo='util') as votos_util,
                    (SELECT COUNT(*) FROM votos v WHERE v.erro_id=e.id AND v.tipo='nao_util') as votos_nao,
                    (SELECT COUNT(*) FROM comentarios co WHERE co.erro_id=e.id) as total_comentarios
             FROM erros e
             LEFT JOIN categorias c ON c.id=e.categoria_id
             LEFT JOIN usuarios u ON u.id=e.autor_id
             LEFT JOIN usuarios ed ON ed.id=e.editado_por
             WHERE e.status='ativo' '''
    params = []
    if q:
        sql += ' AND (e.titulo LIKE ? OR e.mensagem LIKE ? OR e.descricao LIKE ? OR e.tags LIKE ?)'
        like = f'%{q}%'; params += [like] * 4
    if cat:
        sql += ' AND e.categoria_id=?'; params.append(cat)
    if nivel:
        sql += ' AND e.nivel=?'; params.append(nivel)
    sql += ' ORDER BY votos_util DESC, e.atualizado_em DESC'

    rows = conn.execute(sql, params).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d['tags'] = json.loads(d['tags'] or '[]')
        if uid:
            v = conn.execute("SELECT tipo FROM votos WHERE erro_id=? AND usuario_id=?", (d['id'], uid)).fetchone()
            d['meu_voto'] = v['tipo'] if v else None
        else:
            d['meu_voto'] = None
        result.append(d)
    conn.close()
    return jsonify(result)

@app.route('/api/erros/<int:eid>')
def erro_detalhe(eid):
    conn = get_db()
    uid  = cu()['id'] if cu() else None
    row  = conn.execute('''SELECT e.*,
                                  c.nome as categoria_nome, c.icone as categoria_icone,
                                  u.nome as autor_nome,
                                  ed.nome as editor_nome,
                                  (SELECT COUNT(*) FROM votos v WHERE v.erro_id=e.id AND v.tipo='util') as votos_util,
                                  (SELECT COUNT(*) FROM votos v WHERE v.erro_id=e.id AND v.tipo='nao_util') as votos_nao
                           FROM erros e
                           LEFT JOIN categorias c ON c.id=e.categoria_id
                           LEFT JOIN usuarios u ON u.id=e.autor_id
                           LEFT JOIN usuarios ed ON ed.id=e.editado_por
                           WHERE e.id=?''', (eid,)).fetchone()
    if not row:
        conn.close(); return jsonify({'erro': 'não encontrado'}), 404
    d = dict(row)
    for f in ['tags', 'passos', 'queries_sql']:
        d[f] = json.loads(d[f] or '[]')
    if uid:
        v = conn.execute("SELECT tipo FROM votos WHERE erro_id=? AND usuario_id=?", (eid, uid)).fetchone()
        d['meu_voto'] = v['tipo'] if v else None
    else:
        d['meu_voto'] = None
    cmts = conn.execute('''SELECT co.*,u.nome as autor_nome,u.role as autor_role
        FROM comentarios co LEFT JOIN usuarios u ON u.id=co.autor_id
        WHERE co.erro_id=? ORDER BY co.criado_em ASC''', (eid,)).fetchall()
    d['comentarios'] = [dict(c) for c in cmts]
    conn.close()
    return jsonify(d)

@app.route('/api/erros', methods=['POST'])
def criar_erro():
    e = need_login()
    if e: return e
    d = request.json
    if not d.get('titulo'):
        return jsonify({'erro': 'título obrigatório'}), 400
    conn = get_db(); cur = conn.cursor()
    cur.execute('''INSERT INTO erros(titulo,mensagem,descricao,categoria_id,tags,nivel,passos,queries_sql,notas,autor_id)
        VALUES(?,?,?,?,?,?,?,?,?,?)''', (
        d.get('titulo',''), d.get('mensagem',''), d.get('descricao',''),
        d.get('categoria_id') or None, json.dumps(d.get('tags',[])),
        d.get('nivel','medio'), json.dumps(d.get('passos',[])),
        json.dumps(d.get('queries_sql',[])), d.get('notas',''), cu()['id']))
    conn.commit(); nid = cur.lastrowid; conn.close()
    return jsonify({'id': nid, 'ok': True})

@app.route('/api/erros/<int:eid>', methods=['PUT'])
def editar_erro(eid):
    e = need_login()
    if e: return e
    d = request.json; conn = get_db()
    row = conn.execute("SELECT autor_id FROM erros WHERE id=?", (eid,)).fetchone()
    uid = cu()['id']
    is_own = row and row['autor_id'] == uid
    editado_por = None if (is_own and not is_admin()) else uid
    editado_em  = datetime.now().strftime('%Y-%m-%d %H:%M') if editado_por else None
    conn.execute('''UPDATE erros SET titulo=?,mensagem=?,descricao=?,categoria_id=?,
        tags=?,nivel=?,passos=?,queries_sql=?,notas=?,editado_por=?,editado_em=?,
        atualizado_em=datetime('now','localtime') WHERE id=?''', (
        d.get('titulo',''), d.get('mensagem',''), d.get('descricao',''),
        d.get('categoria_id') or None, json.dumps(d.get('tags',[])),
        d.get('nivel','medio'), json.dumps(d.get('passos',[])),
        json.dumps(d.get('queries_sql',[])), d.get('notas',''),
        editado_por, editado_em, eid))
    conn.commit(); conn.close()
    return jsonify({'ok': True})

@app.route('/api/erros/<int:eid>', methods=['DELETE'])
def deletar_erro(eid):
    e = need_login()
    if e: return e
    if not is_admin(): return jsonify({'erro': 'sem permissão'}), 403
    conn = get_db()
    conn.execute("UPDATE erros SET status='inativo' WHERE id=?", (eid,))
    conn.commit(); conn.close()
    return jsonify({'ok': True})

# ── Votos ──────────────────────────────────────────────────────────────────────
@app.route('/api/erros/<int:eid>/voto', methods=['POST'])
def votar(eid):
    e = need_login()
    if e: return e
    tipo = request.json.get('tipo')
    if tipo not in ('util', 'nao_util'):
        return jsonify({'erro': 'tipo inválido'}), 400
    uid = cu()['id']; conn = get_db()
    ex = conn.execute("SELECT * FROM votos WHERE erro_id=? AND usuario_id=?", (eid, uid)).fetchone()
    if ex:
        if ex['tipo'] == tipo:
            conn.execute("DELETE FROM votos WHERE erro_id=? AND usuario_id=?", (eid, uid))
        else:
            conn.execute("UPDATE votos SET tipo=? WHERE erro_id=? AND usuario_id=?", (tipo, eid, uid))
    else:
        conn.execute("INSERT INTO votos(erro_id,usuario_id,tipo) VALUES(?,?,?)", (eid, uid, tipo))
    conn.commit()
    util = conn.execute("SELECT COUNT(*) FROM votos WHERE erro_id=? AND tipo='util'", (eid,)).fetchone()[0]
    nao  = conn.execute("SELECT COUNT(*) FROM votos WHERE erro_id=? AND tipo='nao_util'", (eid,)).fetchone()[0]
    v    = conn.execute("SELECT tipo FROM votos WHERE erro_id=? AND usuario_id=?", (eid, uid)).fetchone()
    conn.close()
    return jsonify({'votos_util': util, 'votos_nao': nao, 'meu_voto': v['tipo'] if v else None})

# ── Comentários ────────────────────────────────────────────────────────────────
@app.route('/api/erros/<int:eid>/comentarios', methods=['POST'])
def comentar(eid):
    e = need_login()
    if e: return e
    texto = request.json.get('texto', '').strip()
    if not texto: return jsonify({'erro': 'texto vazio'}), 400
    uid = cu()['id']; conn = get_db(); cur = conn.cursor()
    cur.execute("INSERT INTO comentarios(erro_id,autor_id,texto) VALUES(?,?,?)", (eid, uid, texto))
    conn.commit(); cid = cur.lastrowid
    row = conn.execute('''SELECT co.*,u.nome as autor_nome,u.role as autor_role
        FROM comentarios co LEFT JOIN usuarios u ON u.id=co.autor_id WHERE co.id=?''', (cid,)).fetchone()
    conn.close()
    return jsonify(dict(row))

@app.route('/api/comentarios/<int:cid>', methods=['DELETE'])
def del_comentario(cid):
    e = need_login()
    if e: return e
    uid = cu()['id']; conn = get_db()
    c = conn.execute("SELECT * FROM comentarios WHERE id=?", (cid,)).fetchone()
    if not c: conn.close(); return jsonify({'erro': 'não encontrado'}), 404
    if c['autor_id'] != uid and not is_admin():
        conn.close(); return jsonify({'erro': 'sem permissão'}), 403
    conn.execute("DELETE FROM comentarios WHERE id=?", (cid,))
    conn.commit(); conn.close()
    return jsonify({'ok': True})

# ── Stats ──────────────────────────────────────────────────────────────────────
@app.route('/api/stats')
def stats():
    conn = get_db()
    total   = conn.execute("SELECT COUNT(*) FROM erros WHERE status='ativo'").fetchone()[0]
    critico = conn.execute("SELECT COUNT(*) FROM erros WHERE nivel='critico' AND status='ativo'").fetchone()[0]
    cats    = conn.execute('SELECT COUNT(*) FROM categorias').fetchone()[0]
    users   = conn.execute('SELECT COUNT(*) FROM usuarios WHERE ativo=1').fetchone()[0]
    conn.close()
    return jsonify({'total': total, 'critico': critico, 'categorias': cats, 'usuarios': users})

# ── Run local ──────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    import threading, webbrowser
    DB_PATH = os.path.join(os.path.dirname(__file__), 'digisearch.db')
    init_db()
    threading.Timer(1.2, lambda: webbrowser.open('http://127.0.0.1:5199')).start()
    print("=" * 50)
    print("  DigiSearch — http://127.0.0.1:5199")
    print("  Login: admin / f@rmacia147852")
    print("  CTRL+C para encerrar")
    print("=" * 50)
    app.run(port=5199, debug=False)
