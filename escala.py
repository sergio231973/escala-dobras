import streamlit as st
from supabase import create_client
from datetime import datetime

# =========================
# CONFIG
# =========================

SUPABASE_URL = "https://rkrvvmdqkmmlqzjrkwch.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJrcnZ2bWRxa21tbHF6anJrd2NoIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODI1MDYxMjUsImV4cCI6MjA5ODA4MjEyNX0.7CjM3FYaW-bPfXnjeF8raJdNymBSNEZYfQwYCvYSklY"
SENHA_ADMIN = "1234"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
st.set_page_config(page_title="🎮 Escalas da Equipe", page_icon="🎮")

# =========================
# FUNÇÕES
# =========================

def get_fila(tabela):
    return supabase.table(tabela).select("*").order("ordem").execute().data



# =========================
# MEMORIA DA RODADA 3.0
# =========================

def obter_recusados(tabela_controle):
    registros = supabase.table(
        tabela_controle
    ).select("nome,resultado").execute().data

    return {
        str(r["nome"])
        for r in registros
        if str(r["resultado"]).lower() == "recusou"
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

    nova_fila = [
        f for f in fila
        if f["id"] != atual["id"]
    ]

    nova_fila.append(atual)

    for posicao, colaborador in enumerate(nova_fila, start=1):
        supabase.table(tabela).update({
            "ordem": posicao
        }).eq("id", colaborador["id"]).execute()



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
    ).select("*").order(
        "id"
    ).execute().data

    fila_atual = get_fila(
        "fila_dobra"
    )

    recusaram = []
    aceitaram = []
    participantes = []

    for r in registros:

        participantes.append(
            r["nome"]
        )

        if r["resultado"] == "recusou":

            recusaram.append(
                r["nome"]
            )

        elif r["resultado"] == "aceitou":

            aceitaram.append(
                r["nome"]
            )

    nao_participaram = []

    for f in fila_atual:

        if f["nome"] not in participantes:

            nao_participaram.append(
                f["nome"]
            )

    nova_ordem = (
        nao_participaram
        + recusaram
        + aceitaram
    )

    for posicao, nome in enumerate(
        nova_ordem,
        start=1
    ):

        supabase.table(
            "fila_dobra"
        ).update({
            "ordem": posicao
        }).eq(
            "nome",
            nome
        ).execute()

    supabase.table(
        "controle_dobra"
    ).delete().neq(
        "id",
        0
    ).execute()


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
    ).select("*").order(
        "id"
    ).execute().data

    fila_atual = get_fila(
        "fila_viradinha"
    )

    recusaram = []
    aceitaram = []
    participantes = []

    for r in registros:

        participantes.append(
            r["nome"]
        )

        if r["resultado"] == "recusou":

            recusaram.append(
                r["nome"]
            )

        elif r["resultado"] == "aceitou":

            aceitaram.append(
                r["nome"]
            )

    nao_participaram = []

    for f in fila_atual:

        if f["nome"] not in participantes:

            nao_participaram.append(
                f["nome"]
            )

    nova_ordem = (
        nao_participaram
        + recusaram
        + aceitaram
    )

    for posicao, nome in enumerate(
        nova_ordem,
        start=1
    ):

        supabase.table(
            "fila_viradinha"
        ).update({
            "ordem": posicao
        }).eq(
            "nome",
            nome
        ).execute()

    supabase.table(
        "controle_viradinha"
    ).delete().neq(
        "id",
        0
    ).execute()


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

    supabase.table(tabela).delete().eq("nome", nome).execute()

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
       else:
           st.info(
               "✅ Todos os colaboradores foram consultados nesta rodada."
           )

    for i, f in enumerate(fila):

        if i == 0:
            st.markdown(f"👉👷 **{f['nome']}**")

            col1, col2 = st.columns(2)

                        if col1.button("✅ Aceitar", key="dobra_aceitar"):
                mover_aceitou("fila_dobra", proximo)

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

            if col2.button("❌ Recusar", key="dobra_recusar"):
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
            st.write(f"{i+1}º → 👷 {f['nome']}")

    st.divider()

    if st.button(
        "🏁 Fechar Dobra",
        key="fechar_dobra_btn"
    ):

        fechar_dobra()

        st.success(
            "✅ Fila reorganizada com sucesso!"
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
# VIRADINHA OURO
# =========================


with tab_viradinha:
    fila = get_fila("fila_viradinha")

    st.subheader("Viradinha Ouro")

    st.success(
        f"🏆 Operador da Vez: {fila[0]['nome']}"
    )
    for i, f in enumerate(fila):

        if i == 0:
            st.markdown(f"👉🥇 **{f['nome']}**")

            col1, col2 = st.columns(2)

            if col1.button("✅ Aceitar", key="vir_aceitar"):
                import time

                with st.spinner(
                    f"👷 {f['nome']} caminhando para a dobra..."
                ):
                    time.sleep(2)

                mover_fila("fila_viradinha", f)

                registrar_hist("hist_viradinha",
                               f["nome"],
                               "aceitou"
                )

                registrar_controle_viradinha(
                     f["nome"],
                     "aceitou"
                )

                supabase.table(
                    "viradinha_hoje"
                ).insert({
                    "nome": f["nome"]
                }).execute()

                st.rerun()

            if col2.button("❌ Recusar", key="vir_recusar"):
                import time

                with st.spinner(
                    f"👷 {f['nome']} indo para o final da fila..."
                ):
                    time.sleep(2)

                mover_fila("fila_viradinha", f)
                registrar_hist(
                    "hist_viradinha",
                    f["nome"],
                    "recusou"
                )

                registrar_controle_viradinha(
                    f["nome"],
                    "recusou"
                )
                
                st.rerun()

        else:
            st.write(f"{i+1}º → 🥇 {f['nome']}")

    st.divider()

    if st.button(
        "🏁 Fechar Viradinha",
        key="fechar_viradinha_btn"
    ):

        fechar_viradinha()

        st.success(
            "✅ Viradinha reorganizada!"
        )

        st.rerun()


    viradinha = supabase.table(
        "viradinha_hoje"
    ).select("*").execute().data

    st.subheader(
        "🏆 Ficaram na Viradinha Ouro"
    )

    if viradinha:

        for v in viradinha:
            st.write(f"🥇 {v['nome']}")

        if st.button(
            "🧹 Limpar Lista da Viradinha"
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
