import streamlit as st
from supabase import create_client
from datetime import datetime

# =========================
# CONFIG
# =========================

SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
SENHA_ADMIN = st.secrets["SENHA_ADMIN"]

cliente_original = create_client(SUPABASE_URL, SUPABASE_KEY)
st.set_page_config(page_title="🎮 Escalas da Equipe", page_icon="🎮")


# =========================
# AMBIENTE DE TESTES
# =========================

TABELAS_TESTE = {
    "fila_dobra": "teste_fila_dobra",
    "fila_viradinha": "teste_fila_viradinha",
    "controle_dobra": "teste_controle_dobra",
    "controle_viradinha": "teste_controle_viradinha",
    "hist_dobra": "teste_hist_dobra",
    "hist_viradinha": "teste_hist_viradinha",
    "dobra_hoje": "teste_dobra_hoje",
    "viradinha_hoje": "teste_viradinha_hoje"
}


# =========================
# PROTECAO DO AMBIENTE DE TESTES
# =========================

class SupabaseTeste:
    def __init__(self, cliente):
        self.cliente = cliente

    def table(self, nome):
        if nome not in TABELAS_TESTE:
            raise ValueError(
                f"Tabela não autorizada no ambiente de testes: {nome}"
            )

        return self.cliente.table(TABELAS_TESTE[nome])

# Ativa o cliente protegido
supabase = SupabaseTeste(cliente_original)


# =========================
# FUNÇÕES
# =========================

def get_fila(tabela):
    dados = (
        supabase.table(tabela)
        .select("*")
        .order("ordem")
        .execute()
        .data
    )

    for registro in dados:
        if "Nome" in registro:
            registro["nome"] = registro["Nome"]

    return dados



# =========================
# MEMORIA DA RODADA 3.0
# =========================

def obter_recusados(tabela_controle):

    registros = (
        supabase.table(tabela_controle)
        .select("*")
        .execute()
        .data
    )

    return {
        str(r["nome"])
        for r in registros
        if str(r["resultado"]).lower() in ("recusou", "aceitou")
    }
    

# =========================
# CONTROLE DE CONSULTAS 3.0
# =========================

def proximo_para_consulta(fila, recusados):

    for colaborador in fila:

        if colaborador["nome"] not in recusados:
            return colaborador

    return None

# =========================
# ESCALA 3.0 - NOVA LOGICA
# =========================

def mover_aceitou(tabela, atual):

    fila = get_fila(tabela)

    if not fila:
        return False

    ids = [f["id"] for f in fila]

    if atual["id"] not in ids:
        return False

    nova_fila = [
        f for f in fila
        if f["id"] != atual["id"]
    ]

    nova_fila.append(atual)

    for posicao, colaborador in enumerate(nova_fila, start=1):
        supabase.table(tabela).update({
            "ordem": posicao
        }).eq("id", colaborador["id"]).execute()

    return True


def mover_fila(tabela, atual):
    fila = get_fila(tabela)

    # Remove o atual da lista
    fila_sem_atual = [
        f for f in fila
        if f["id"] != atual["id"]
    ]

    # Reorganiza a fila
    for i, f in enumerate(fila_sem_atual, start=1):
        supabase.table(tabela).update({
            "ordem": i
        }).eq("id", f["id"]).execute()

    # Coloca o atual no final
    supabase.table(tabela).update({
        "ordem": len(fila)
    }).eq("id", atual["id"]).execute()

def registrar_hist(tabela, nome, acao):
    supabase.table(tabela).insert({
        "nome": nome,
        "acao": acao,
        "data": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }).execute()

def registrar_controle_dobra(nome, resultado):
    try:
        supabase.table(
            "controle_dobra"
        ).insert({
            "nome": str(nome),
            "resultado": str(resultado)
        }).execute()

    except Exception as e:
        st.error(
            f"ERRO CONTROLE_DOBRA: {str(e)}"
        )
        raise
        


def fechar_dobra():

    registros = supabase.table(
        "controle_dobra"
    ).select("*").order("id").execute().data

    if not registros:
        return

    supabase.table(
        "controle_dobra"
    ).delete().neq("id", 0).execute()


def registrar_controle_viradinha(nome, resultado):
    try:
        supabase.table(
            "controle_viradinha"
        ).insert({
            "nome": str(nome),
            "resultado": str(resultado)
        }).execute()

    except Exception as e:
        st.error(
            f"ERRO CONTROLE_VIRADINHA: {str(e)}"
        )
        raise


def fechar_viradinha():

    registros = supabase.table(
        "controle_viradinha"
    ).select("*").order("id").execute().data

    if not registros:
        return

    supabase.table(
        "controle_viradinha"
    ).delete().neq("id", 0).execute()
    

def salvar_backup_fila():

    try:

        supabase.table(
            "backup_fila_dobra"
        ).delete().neq(
            "id",
            0
        ).execute()

        fila = get_fila(
            "fila_dobra"
        )

        for f in fila:

            supabase.table(
                "backup_fila_dobra"
            ).insert({
                "nome": f["nome"],
                "ordem": f["ordem"]
            }).execute()

        supabase.table(
            "backup_dobra_hoje"
        ).delete().neq(
            "id",
            0
        ).execute()

        ficaram = supabase.table(
            "dobra_hoje"
        ).select("*").execute().data

        for p in ficaram:

            supabase.table(
                "backup_dobra_hoje"
            ).insert({
                "nome": p["nome"]
            }).execute()

        st.success("✅ Backup salvo")

    except Exception as e:

        st.error(f"ERRO BACKUP: {e}")


def restaurar_backup_fila():

    backup = supabase.table(
        "backup_fila_dobra"
    ).select("*").order(
        "ordem"
    ).execute().data

    for item in backup:

        supabase.table(
            "fila_dobra"
        ).update({
            "ordem": item["ordem"]
        }).eq(
            "nome",
            item["nome"]
        ).execute()

    # Limpa dobra atual
    supabase.table(
        "dobra_hoje"
    ).delete().neq(
        "id",
        0
    ).execute()

    # Restaura dobra salva
    dobra_backup = supabase.table(
        "backup_dobra_hoje"
    ).select("*").execute().data

    for p in dobra_backup:

        supabase.table(
            "dobra_hoje"
        ).insert({
            "nome": p["nome"]
        }).execute()
        

def adicionar_colaborador(tabela, nome):
    fila = get_fila(tabela)

    ultima_ordem = len(fila) + 1

    supabase.table(tabela).insert({
        "nome": nome,
        "ordem": ultima_ordem
    }).execute()


def remover_colaborador(tabela, nome):

    supabase.table(tabela).delete().eq(
        "nome", nome
    ).execute()

    fila = get_fila(tabela)

    for i, f in enumerate(fila, start=1):
        supabase.table(tabela).update({
            "ordem": i
        }).eq("id", f["id"]).execute()

    return True


def obter_ultima_movimentacao():

    ultima_dobra = supabase.table(
        "hist_dobra"
    ).select("*").order("id", desc=True).limit(1).execute().data

    ultima_vir = supabase.table(
        "hist_viradinha"
    ).select("*").order("id", desc=True).limit(1).execute().data

    registros = []

    if ultima_dobra:
        ultimo = ultima_dobra[0]
        ultimo["tipo"] = "📋 Dobra"
        registros.append(ultimo)

    if ultima_vir:
        ultimo = ultima_vir[0]
        ultimo["tipo"] = "🏆 Viradinha Ouro"
        registros.append(ultimo)

    if not registros:
        return None

    registros.sort(
        key=lambda x: x["data"],
        reverse=True
    )

    return registros[0]
        
# =========================
# INTERFACE
# =========================

st.title("ESCALA DA EQUIPE 🚢")

tab_dobra, tab_viradinha, tab_hist, tab_admin = st.tabs(
    ["📋 Dobra", "🥇 Viradinha Ouro", "📜 Histórico", "🔐 Admin"]
)

# =========================
# DOBRA
# =========================

with tab_dobra:
    fila = get_fila("fila_dobra")

    recusados = obter_recusados("controle_dobra")
    proximo = proximo_para_consulta(fila, recusados)

    st.subheader("Fila da Dobra")

    if proximo:
        st.success(
            f"🎯 Operador da Vez: {proximo['nome']}"
        )

        col1, col2 = st.columns(2)
        

        with col1:
            if st.button("✅ Aceitar", key="dobra_aceitar"):
                if not mover_aceitou("fila_dobra", proximo):
                    st.error("Não foi possível movimentar o colaborador.")
                    st.stop()

                registrar_hist(
                    "hist_dobra",
                    proximo["nome"],
                    "aceitou"
                )

                registrar_controle_dobra(
                    proximo["nome"],
                    "aceitou"
                )

                supabase.table("dobra_hoje").insert({
                    "nome": proximo["nome"]
                }).execute()

                st.rerun()

        with col2:
            if st.button("❌ Recusar", key="dobra_recusar"):
                registrar_hist(
                    "hist_dobra",
                        proximo["nome"],
                        "recusou"
                )

                registrar_controle_dobra(
                    proximo["nome"],
                    "recusou"
                )

                st.rerun()
    else:
        st.info(
            "✅ Todos os colaboradores foram consultados nesta rodada."
        )

    st.subheader("📋 Ordem da Fila")

    for i, f in enumerate(fila, start=1):
        st.write(f"{i}º → 👷 {f['nome']}")

    if st.button(
        "🏁 Fechar Dobra",
        key="fechar_dobra_btn"
    ):

        fechar_dobra()

        st.success(
            "✅ Rodada da Dobra encerrada com sucesso!"
        )

        st.rerun()

    ficaram = supabase.table(
        "dobra_hoje"
    ).select("*").execute().data

    if ficaram:

        data_dobra = str(ficaram[-1]["data"])[:10]

        hoje = datetime.now().strftime("%Y-%m-%d")

        if data_dobra == hoje:
            st.subheader("📌 Ficaram na Dobra de Hoje")
        else:
            st.subheader("📌 Ficaram na Última Dobra")

        for p in ficaram:
            st.write(f"👷 {p['nome']}")

        if st.button("🧹 Limpar Lista da Dobra"):
            supabase.table(
                "dobra_hoje"
            ).delete().neq("id", 0).execute()

            st.rerun()

    else:

        st.subheader("📌 Ficaram na Última Dobra")

        st.write("—")

# =========================
# VIRADINHA OURO 3.0
# =========================


with tab_viradinha:

    fila = get_fila("fila_viradinha")

    respondidos = obter_recusados("controle_viradinha")

    proximo = proximo_para_consulta(
        fila,
        respondidos
    )

    st.subheader("🏆 Viradinha Ouro")

    if proximo:

        st.success(
            f"🏆 Operador da Vez: {proximo['nome']}"
        )

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "✅ Aceitar",
                key="vir_aceitar"
            ):

                if not mover_aceitou(
                    "fila_viradinha",
                    proximo
                ):
                    st.error(
                        "Não foi possível movimentar o colaborador."
                    )
                    st.stop()

                registrar_hist(
                    "hist_viradinha",
                    proximo["nome"],
                    "aceitou"
                )

                registrar_controle_viradinha(
                    proximo["nome"],
                    "aceitou"
                )

                supabase.table(
                    "viradinha_hoje"
                ).insert({
                    "nome": proximo["nome"]
                }).execute()

                st.rerun()

        with col2:

            if st.button(
                "❌ Recusar",
                key="vir_recusar"
            ):

                registrar_hist(
                    "hist_viradinha",
                    proximo["nome"],
                    "recusou"
                )

                registrar_controle_viradinha(
                    proximo["nome"],
                    "recusou"
                )

                st.rerun()

    else:

        st.info(
            "✅ Todos os colaboradores foram consultados nesta rodada."
        )

    st.subheader("📋 Ordem da Viradinha")

    for i, f in enumerate(fila, start=1):

        st.write(
            f"{i}º → 🥇 {f['nome']}"
        )

    st.divider()

    if st.button(
        "🏁 Fechar Viradinha",
        key="fechar_viradinha_btn"
    ):
        fechar_viradinha()
        st.rerun()
        

    viradinha = supabase.table(
        "viradinha_hoje"
    ).select("*").execute().data

    st.subheader(
        "🏆 Ficaram na Viradinha Ouro"
    )

    if viradinha:

        for v in viradinha:

            st.write(
                f"🥇 {v['nome']}"
            )

        if st.button(
            "🧹 Limpar Lista da Viradinha",
            key="limpar_viradinha"
        ):

            supabase.table(
                "viradinha_hoje"
            ).delete().neq(
                "id",
                0
            ).execute()

            st.rerun()

    else:

        st.write("—")
            
# =========================
# HISTÓRICO
# =========================

with tab_hist:
    st.subheader("📋 Dobras")
    for h in supabase.table("hist_dobra").select("*").order("id", desc=True).execute().data:
        st.write(f"{h['nome']} — {h['acao']} — {h['data']}")

    st.subheader("🥇 Viradinha Ouro")
    for h in supabase.table("hist_viradinha").select("*").order("id", desc=True).execute().data:
        st.write(f"{h['nome']} — {h['acao']} — {h['data']}")
        

# =========================
# ADMIN
# =========================


with tab_admin:
    senha = st.text_input("Senha do administrador", type="password")

    if senha == SENHA_ADMIN:
        st.success("Modo administrador ativado ✅")

        st.subheader("👥 Gerenciar Colaboradores")

        tabela_escolhida = st.selectbox(
            "Escala",
            ["fila_dobra", "fila_viradinha"]
        )

        novo_nome = st.text_input("Nome do colaborador")

        col1, col2 = st.columns(2)

        with col1:
            if st.button("➕ Adicionar Colaborador"):
                if novo_nome:
                    adicionar_colaborador(
                        tabela_escolhida,
                        novo_nome
                    )
                    st.success(f"{novo_nome} adicionado ao fim da fila.")
                    st.rerun()

        with col2:
            if st.button("➖ Remover Colaborador"):
                if novo_nome:
                    remover_colaborador(
                        tabela_escolhida,
                        novo_nome
                    )
                    st.success(f"{novo_nome} removido.")
                    st.rerun()

        
        st.divider()

        st.subheader("🛡️ Segurança da Fila")

        if st.button("💾 Salvar Backup da Fila"):

            salvar_backup_fila()

            st.success(
                "✅ Backup da fila salvo com sucesso!"
            )


        if st.button("🔄 Restaurar Backup"):

            restaurar_backup_fila()

            st.success(
                "✅ Backup restaurado com sucesso!"
            )

            st.rerun()
            
            

        if st.button("🚨 RESETAR HISTÓRICOS"):
            
            supabase.table("hist_dobra").delete().neq("id", 0).execute()
            
            supabase.table("hist_viradinha").delete().neq("id", 0).execute()
            
            supabase.table("dobra_hoje").delete().neq("id", 0).execute()

            st.success("Históricos limpos.")

            st.rerun()

    
    else:
        st.info("Área restrita 🔒")
