"""Popula o ambiente local com um cenário completo e 100% fictício via API /api/v1.

O script é idempotente e respeita integralmente as regras de domínio, máquina de estados
e segregação de funções do SGA. Nunca deve ser executado em produção.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import httpx

RAIZ = Path(__file__).resolve().parents[1]
ENV_PATH = RAIZ / ".env"
AMBIENTES_BLOQUEADOS = frozenset({"production", "prod"})

CATEGORIAS_DEMO = (
    "Auditoria Operacional",
    "Controles Financeiros",
    "Conformidade de Estoque",
)

CATALOGO_DEMO: tuple[dict[str, str], ...] = (
    {
        "titulo": "Conferência de caixa e fundo fixo",
        "descricao": "Contagem física cega de numerário e confronto com o saldo contábil.",
        "peso": "2.0",
        "teste_modelo": "Contagem física cega de numerário e confronto com saldo contábil.",
        "extensao_modelo": "100% dos caixas ativos",
        "criterio_modelo": "Integral",
        "observacao_modelo": "Verificar aderência à política interna vigente.",
    },
    {
        "titulo": "Inventário cíclico e acuracidade de estoque",
        "descricao": "Contagem amostral de itens curva A e reconciliação de divergências.",
        "peso": "2.5",
        "teste_modelo": "Contagem amostral de itens curva A e reconciliação de divergências.",
        "extensao_modelo": "60 SKUs de maior giro",
        "criterio_modelo": "Curva ABC",
        "observacao_modelo": "Confrontar ajustes registrados no período.",
    },
    {
        "titulo": "Conciliação bancária e recebíveis",
        "descricao": "Reconciliação entre extrato bancário, sistema ERP e carteira de títulos.",
        "peso": "2.0",
        "teste_modelo": "Reconciliação entre extrato bancário, sistema ERP e carteira de títulos.",
        "extensao_modelo": "90 dias de movimentação",
        "criterio_modelo": "Amostragem estratificada",
        "observacao_modelo": "Validar baixas e pendências acima de 30 dias.",
    },
    {
        "titulo": "Segregação de acessos no ERP",
        "descricao": "Revisão de perfis privilegiados, logs de alteração e acessos inativos.",
        "peso": "1.5",
        "teste_modelo": "Revisão de perfis privilegiados e logs de alteração.",
        "extensao_modelo": "Todos os usuários ativos",
        "criterio_modelo": "Base integral",
        "observacao_modelo": "Conferir movimentações recentes de cargo.",
    },
    {
        "titulo": "Conformidade de notas fiscais e recebimento",
        "descricao": "Conferência de pedidos de compra, canhotos e alçadas de aprovação.",
        "peso": "1.5",
        "teste_modelo": "Conferência de pedidos de compra, canhotos e alçadas de aprovação.",
        "extensao_modelo": "45 processos selecionados",
        "criterio_modelo": "Aleatória por valor",
        "observacao_modelo": "Confirmar aceite eletrônico e documentação de suporte.",
    },
)

FILIAIS_DEMO: tuple[dict[str, str], ...] = (
    {
        "nome": "Unidade Centro",
        "cidade": "São Paulo",
        "uf": "SP",
        "gestor_nome": "Mariana Tavares",
        "gestor_tratamento": "Sra.",
        "centro_custo": "CC-1010",
    },
    {
        "nome": "Unidade Sul",
        "cidade": "Curitiba",
        "uf": "PR",
        "gestor_nome": "Eduardo Nogueira",
        "gestor_tratamento": "Sr.",
        "centro_custo": "CC-2040",
    },
    {
        "nome": "Unidade Leste",
        "cidade": "Campinas",
        "uf": "SP",
        "gestor_nome": "Patrícia Almeida",
        "gestor_tratamento": "Sra.",
        "centro_custo": "CC-3020",
    },
    {
        "nome": "Unidade Norte",
        "cidade": "Belo Horizonte",
        "uf": "MG",
        "gestor_nome": "Henrique Campos",
        "gestor_tratamento": "Sr.",
        "centro_custo": "CC-4015",
    },
)

USUARIOS_DEMO: tuple[dict[str, Any], ...] = (
    {
        "codigo": "GER-001",
        "username": "rafael.monteiro",
        "nome_completo": "Rafael Monteiro",
        "role": "MANAGER",
        "cargo_funcional": "Gerente de Auditoria Interna",
        "data_admissao": "2020-06-01",
    },
    {
        "codigo": "AUD-001",
        "username": "camila.ferreira",
        "nome_completo": "Camila Ferreira",
        "role": "AUDITOR",
        "gerente_codigo": "GER-001",
        "cargo_funcional": "Auditora Operacional Sênior",
        "data_admissao": "2022-02-10",
    },
    {
        "codigo": "AUD-002",
        "username": "lucas.andrade",
        "nome_completo": "Lucas Andrade",
        "role": "AUDITOR",
        "gerente_codigo": "GER-001",
        "cargo_funcional": "Auditor Operacional Pleno",
        "data_admissao": "2023-08-21",
    },
)

SITUACOES_EXIGEM_PLANO = frozenset(
    {
        "SEM_IRREGULARIDADES_COM_RESSALVA",
        "IRREGULARIDADE_LEVE",
        "IRREGULARIDADE_GRAVE",
        "FRAUDE",
    }
)


def _load_dotenv() -> None:
    if not ENV_PATH.is_file():
        return
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _login(
    client: Any,
    api_base: str,
    identificadores: Sequence[str],
    senha: str,
) -> str:
    for ident in identificadores:
        if not ident:
            continue
        resp = client.post(
            f"{api_base}/auth/login",
            json={"identificador": ident, "senha": senha},
        )
        if resp.status_code == 200:
            token: str = resp.json()["access_token"]
            return token
    msg = (
        f"Falha no login para {list(identificadores)}. "
        "Verifique SGA_ADMIN_SENHA / SGA_DEMO_SENHA no .env."
    )
    raise RuntimeError(msg)


def _garantir_categorias(
    client: Any,
    api_base: str,
    headers: dict[str, str],
) -> dict[str, int]:
    resp = client.get(
        f"{api_base}/categorias", headers=headers, params={"page": 1, "size": 100}
    )
    resp.raise_for_status()
    mapa: dict[str, int] = {item["nome"]: item["id"] for item in resp.json()["items"]}
    for nome in CATEGORIAS_DEMO:
        if nome in mapa:
            continue
        criado = client.post(
            f"{api_base}/categorias", headers=headers, json={"nome": nome}
        )
        criado.raise_for_status()
        mapa[nome] = criado.json()["id"]
    return mapa


def _garantir_tipo_geral(client: Any, api_base: str, headers: dict[str, str]) -> int:
    resp = client.get(
        f"{api_base}/tipos-negocio", headers=headers, params={"page": 1, "size": 100}
    )
    resp.raise_for_status()
    itens = resp.json()["items"]
    geral = next((t for t in itens if t["codigo"] == "GERAL"), itens[0])
    tipo_id: int = geral["id"]
    return tipo_id


def _garantir_catalogo(
    client: Any,
    api_base: str,
    headers: dict[str, str],
    tipo_negocio_id: int,
) -> dict[str, int]:
    resp = client.get(
        f"{api_base}/catalogo-atividades-padrao",
        headers=headers,
        params={"page": 1, "size": 100, "tipo_negocio_id": tipo_negocio_id},
    )
    resp.raise_for_status()
    mapa: dict[str, int] = {item["titulo"]: item["id"] for item in resp.json()["items"]}
    for spec in CATALOGO_DEMO:
        titulo = spec["titulo"]
        if titulo in mapa:
            continue
        payload = {"tipo_negocio_id": tipo_negocio_id, **spec}
        criado = client.post(
            f"{api_base}/catalogo-atividades-padrao",
            headers=headers,
            json=payload,
        )
        criado.raise_for_status()
        mapa[titulo] = criado.json()["id"]
    return mapa


def _garantir_filiais(
    client: Any,
    api_base: str,
    headers: dict[str, str],
    tipo_negocio_id: int,
    catalogo_ids: list[int],
) -> dict[str, int]:
    resp = client.get(
        f"{api_base}/filiais", headers=headers, params={"page": 1, "size": 100}
    )
    resp.raise_for_status()
    mapa: dict[str, int] = {item["nome"]: item["id"] for item in resp.json()["items"]}
    for spec in FILIAIS_DEMO:
        nome = spec["nome"]
        if nome in mapa:
            continue
        payload = {
            **spec,
            "tipo_negocio_id": tipo_negocio_id,
            "catalogo_padrao_ids": catalogo_ids,
        }
        criado = client.post(f"{api_base}/filiais", headers=headers, json=payload)
        criado.raise_for_status()
        mapa[nome] = criado.json()["id"]
    return mapa


def _garantir_usuarios(
    client: Any,
    api_base: str,
    headers: dict[str, str],
    demo_senha: str,
) -> dict[str, int]:
    resp = client.get(
        f"{api_base}/usuarios", headers=headers, params={"page": 1, "size": 100}
    )
    resp.raise_for_status()
    mapa: dict[str, int] = {item["codigo"]: item["id"] for item in resp.json()["items"]}
    for spec in USUARIOS_DEMO:
        codigo = spec["codigo"]
        if codigo in mapa:
            continue
        payload: dict[str, Any] = {
            "codigo": codigo,
            "username": spec["username"],
            "nome_completo": spec["nome_completo"],
            "senha": demo_senha,
            "role": spec["role"],
            "cargo_funcional": spec["cargo_funcional"],
            "data_admissao": spec["data_admissao"],
            "ativo": True,
        }
        if "gerente_codigo" in spec:
            payload["gerente_id"] = mapa[spec["gerente_codigo"]]
        criado = client.post(f"{api_base}/usuarios", headers=headers, json=payload)
        criado.raise_for_status()
        mapa[codigo] = criado.json()["id"]
    return mapa


def _listar_auditorias_por_chave(
    client: Any,
    api_base: str,
    headers: dict[str, str],
) -> dict[tuple[int, int, str], dict[str, Any]]:
    resp = client.get(
        f"{api_base}/auditorias", headers=headers, params={"page": 1, "size": 100}
    )
    resp.raise_for_status()
    return {
        (item["filial_id"], item["categoria_id"], item["data_inicio"]): item
        for item in resp.json()["items"]
    }


def _specs_auditorias(ano: int) -> list[dict[str, Any]]:
    return [
        {
            "chave": "centro_op",
            "filial": "Unidade Centro",
            "categoria": "Auditoria Operacional",
            "responsavel": "AUD-001",
            "equipe": ["AUD-002"],
            "data_inicio": f"{ano}-02-02",
            "data_final": f"{ano}-02-06",
            "status_alvo": "CONCLUIDO",
            "texto_introdutorio": (
                "Relatório executivo da auditoria operacional conduzida na Unidade Centro, "
                "com foco em controles internos, numerário, estoque e alçadas."
            ),
            "sugestoes_orientacoes": (
                "Reforçar rotina semanal de conferência de caixa e instituir revisão "
                "bimestral de perfis privilegiados no ERP."
            ),
            "contexto_apresentacao": (
                "Apresentação executiva concluída com a gerência local da unidade."
            ),
            "plano": {
                "descricao_acoes": (
                    "1) Atualizar matriz de alçadas no ERP. "
                    "2) Reciclar equipe de recebimento. "
                    "3) Anexar justificativa formal aos ajustes de estoque."
                ),
                "prazo_alvo": f"{ano}-03-20",
                "responsavel": "Mariana Tavares (Gerência da Unidade)",
            },
            "atividades": {
                "Conferência de caixa e fundo fixo": {
                    "situacao": "SEM_IRREGULARIDADES",
                    "testes_realizados": "Contagem cega de 3 terminais e fundo fixo.",
                    "periodo_abrangido": f"Jan/{ano}",
                    "horas_gastas": "4.50",
                    "observacao_resumo": "Saldos físicos compatíveis com os relatórios do ERP.",
                },
                "Inventário cíclico e acuracidade de estoque": {
                    "situacao": "SEM_IRREGULARIDADES_COM_RESSALVA",
                    "testes_realizados": "Confronto físico x contábil de 60 SKUs da curva A.",
                    "periodo_abrangido": f"Jan/{ano}",
                    "horas_gastas": "8.00",
                    "observacao_resumo": "Acuracidade de 98,2%, com 2 divergências menores.",
                    "nao_conformidade": "Ajustes de estoque registrados sem anexo justificativo.",
                    "recomendacao": "Anexar memória de cálculo e evidência antes da aprovação.",
                },
                "Conciliação bancária e recebíveis": {
                    "situacao": "SEM_IRREGULARIDADES",
                    "testes_realizados": "Conciliação de extratos bancários e recebíveis.",
                    "periodo_abrangido": f"Nov–Jan/{ano}",
                    "horas_gastas": "6.00",
                    "observacao_resumo": "Pendências antigas corretamente baixadas.",
                },
                "Segregação de acessos no ERP": {
                    "situacao": "IRREGULARIDADE_LEVE",
                    "testes_realizados": "Revisão de 48 usuários ativos e perfis financeiros.",
                    "periodo_abrangido": f"Fev/{ano}",
                    "horas_gastas": "3.50",
                    "observacao_resumo": "Identificadas 2 contas com perfil acima da função.",
                    "nao_conformidade": "Ausência de revisão trimestral após troca de cargo.",
                    "recomendacao": "Implantar revisão trimestral com dupla validação.",
                },
                "Conformidade de notas fiscais e recebimento": {
                    "situacao": "SEM_IRREGULARIDADES",
                    "testes_realizados": "Teste de conformidade em 45 processos de entrada.",
                    "periodo_abrangido": f"Jan/{ano}",
                    "horas_gastas": "5.00",
                    "observacao_resumo": "Todos os processos possuíam pedido e aceite.",
                },
            },
        },
        {
            "chave": "leste_fin",
            "filial": "Unidade Leste",
            "categoria": "Controles Financeiros",
            "responsavel": "AUD-002",
            "equipe": [],
            "data_inicio": f"{ano}-03-09",
            "data_final": f"{ano}-03-13",
            "status_alvo": "CONCLUIDO",
            "contexto_apresentacao": f"Reunião de encerramento realizada em 13/03/{ano}.",
            "situacao_padrao": "SEM_IRREGULARIDADES",
        },
        {
            "chave": "norte_est",
            "filial": "Unidade Norte",
            "categoria": "Conformidade de Estoque",
            "responsavel": "AUD-001",
            "equipe": [],
            "data_inicio": f"{ano}-04-13",
            "data_final": f"{ano}-04-17",
            "status_alvo": "CONCLUIDO",
            "contexto_apresentacao": "Encerrado com plano de ação acordado com a operação.",
            "plano": {
                "descricao_acoes": "Implantar checklist de conferência cega no recebimento.",
                "prazo_alvo": f"{ano}-05-30",
                "responsavel": "Henrique Campos (Gerência da Unidade)",
            },
            "situacao_padrao": "SEM_IRREGULARIDADES",
            "atividades": {
                "Inventário cíclico e acuracidade de estoque": {
                    "situacao": "SEM_IRREGULARIDADES_COM_RESSALVA",
                    "nao_conformidade": "Divergência pontual na conferência de recebimento.",
                    "recomendacao": "Reforçar checklist cego na doca de entrada.",
                }
            },
        },
        {
            "chave": "centro_fin",
            "filial": "Unidade Centro",
            "categoria": "Controles Financeiros",
            "responsavel": "AUD-002",
            "equipe": [],
            "data_inicio": f"{ano}-06-08",
            "data_final": f"{ano}-06-12",
            "status_alvo": "APROVADO",
            "situacao_padrao": "SEM_IRREGULARIDADES",
        },
        {
            "chave": "sul_op",
            "filial": "Unidade Sul",
            "categoria": "Auditoria Operacional",
            "responsavel": "AUD-001",
            "equipe": ["AUD-002"],
            "data_inicio": f"{ano}-08-17",
            "data_final": f"{ano}-08-21",
            "status_alvo": "PENDENTE_REVISAO",
            "texto_introdutorio": (
                "Auditoria operacional planejada para avaliação de controles de caixa, "
                "estoque, conciliação e acessos privilegiados da Unidade Sul."
            ),
            "plano": {
                "descricao_acoes": (
                    "Formalizar apuração da diferença de caixa e ativar alerta "
                    "preventivo de validade no estoque."
                ),
                "prazo_alvo": f"{ano}-09-30",
                "responsavel": "Eduardo Nogueira (Gerência da Unidade)",
            },
            "atividades": {
                "Conferência de caixa e fundo fixo": {
                    "situacao": "IRREGULARIDADE_GRAVE",
                    "testes_realizados": "Contagem cega de 4 caixas e cofre auxiliar.",
                    "periodo_abrangido": f"Jul–Ago/{ano}",
                    "horas_gastas": "5.00",
                    "observacao_resumo": "Diferença apurada de R$ 2.840,00 sem ocorrência.",
                    "nao_conformidade": "Divergência recorrente no fechamento do fundo fixo.",
                    "recomendacao": "Formalizar apuração e instituir conferência diária.",
                },
                "Inventário cíclico e acuracidade de estoque": {
                    "situacao": "IRREGULARIDADE_LEVE",
                    "periodo_abrangido": f"Ago/{ano}",
                    "horas_gastas": "7.50",
                    "nao_conformidade": "Lotes próximos ao vencimento sem sinalização.",
                    "recomendacao": "Ativar alerta preventivo com 30 dias de antecedência.",
                },
                "Conciliação bancária e recebíveis": {
                    "situacao": "SEM_IRREGULARIDADES_COM_RESSALVA",
                    "periodo_abrangido": f"Jun–Jul/{ano}",
                    "horas_gastas": "4.00",
                    "nao_conformidade": "Lançamento bancário não classificado há 12 dias.",
                    "recomendacao": "Regularizar classificação em até 5 dias úteis.",
                },
                "Segregação de acessos no ERP": {
                    "situacao": "SEM_IRREGULARIDADES",
                    "periodo_abrangido": f"Ago/{ano}",
                    "horas_gastas": "3.00",
                },
                "Conformidade de notas fiscais e recebimento": {
                    "situacao": "SEM_IRREGULARIDADES",
                    "periodo_abrangido": f"Jul/{ano}",
                    "horas_gastas": "4.50",
                },
            },
        },
        {
            "chave": "leste_est",
            "filial": "Unidade Leste",
            "categoria": "Conformidade de Estoque",
            "responsavel": "AUD-002",
            "equipe": [],
            "data_inicio": f"{ano}-09-14",
            "data_final": f"{ano}-09-18",
            "status_alvo": "PENDENTE_REVISAO",
            "plano": {
                "descricao_acoes": "Padronizar inventário rotativo quinzenal de itens críticos.",
                "prazo_alvo": f"{ano}-10-25",
                "responsavel": "Patrícia Almeida (Gerência da Unidade)",
            },
            "situacao_padrao": "SEM_IRREGULARIDADES",
            "atividades": {
                "Inventário cíclico e acuracidade de estoque": {
                    "situacao": "IRREGULARIDADE_LEVE",
                    "nao_conformidade": "Atraso na contagem cíclica quinzenal.",
                    "recomendacao": "Estabelecer calendário fixo com confirmação gerencial.",
                }
            },
        },
        {
            "chave": "norte_op",
            "filial": "Unidade Norte",
            "categoria": "Auditoria Operacional",
            "responsavel": "AUD-001",
            "equipe": [],
            "data_inicio": f"{ano}-10-19",
            "data_final": f"{ano}-10-23",
            "status_alvo": "EM_ELABORACAO",
        },
        {
            "chave": "sul_fin",
            "filial": "Unidade Sul",
            "categoria": "Controles Financeiros",
            "responsavel": "AUD-002",
            "equipe": [],
            "data_inicio": f"{ano}-11-09",
            "data_final": None,
            "status_alvo": "EM_ELABORACAO",
        },
    ]


def _garantir_auditoria_e_fluxo(
    client: Any,
    api_base: str,
    spec: dict[str, Any],
    *,
    filial_id: int,
    categoria_id: int,
    usuarios: dict[str, int],
    tokens: dict[str, str],
    existentes: dict[tuple[int, int, str], dict[str, Any]],
) -> dict[str, Any]:
    chave_data = (filial_id, categoria_id, spec["data_inicio"])
    if chave_data in existentes:
        detalhe_resp = client.get(
            f"{api_base}/auditorias/{existentes[chave_data]['id']}",
            headers=_bearer(tokens["GER-001"]),
        )
        detalhe_resp.raise_for_status()
        detalhe: dict[str, Any] = detalhe_resp.json()
        return detalhe

    h_resp = _bearer(tokens[spec["responsavel"]])
    h_ger = _bearer(tokens["GER-001"])

    corpo_abertura: dict[str, Any] = {
        "filial_id": filial_id,
        "categoria_id": categoria_id,
        "data_inicio": spec["data_inicio"],
    }
    if spec.get("data_final"):
        corpo_abertura["data_prevista_termino"] = spec["data_final"]

    criada_resp = client.post(
        f"{api_base}/auditorias", headers=h_resp, json=corpo_abertura
    )
    criada_resp.raise_for_status()
    auditoria: dict[str, Any] = criada_resp.json()
    auditoria_id = auditoria["id"]

    status_alvo = spec["status_alvo"]
    if status_alvo == "EM_ELABORACAO":
        return auditoria

    meta_patch: dict[str, Any] = {}
    if spec.get("data_final"):
        meta_patch["data_final"] = spec["data_final"]
    if spec.get("texto_introdutorio"):
        meta_patch["texto_introdutorio"] = spec["texto_introdutorio"]
    if spec.get("sugestoes_orientacoes"):
        meta_patch["sugestoes_orientacoes"] = spec["sugestoes_orientacoes"]
    if spec.get("equipe"):
        meta_patch["equipe_participante_ids"] = [usuarios[c] for c in spec["equipe"]]
    if meta_patch:
        upd = client.patch(
            f"{api_base}/auditorias/{auditoria_id}", headers=h_resp, json=meta_patch
        )
        upd.raise_for_status()

    overrides: dict[str, dict[str, Any]] = spec.get("atividades", {})
    situacao_padrao = spec.get("situacao_padrao", "SEM_IRREGULARIDADES")
    exige_plano = False

    for atividade in auditoria["atividades"]:
        payload_at = dict(overrides.get(atividade["atividade_desc"], {}))
        payload_at.setdefault("situacao", situacao_padrao)
        if payload_at["situacao"] in SITUACOES_EXIGEM_PLANO:
            exige_plano = True
        at_resp = client.patch(
            f"{api_base}/auditorias/{auditoria_id}/atividades/{atividade['id']}",
            headers=h_resp,
            json=payload_at,
        )
        at_resp.raise_for_status()

    if exige_plano and spec.get("plano"):
        plano_resp = client.put(
            f"{api_base}/auditorias/{auditoria_id}/plano-acao",
            headers=h_resp,
            json=spec["plano"],
        )
        plano_resp.raise_for_status()

    sub = client.post(f"{api_base}/auditorias/{auditoria_id}/submeter", headers=h_resp)
    sub.raise_for_status()
    auditoria = sub.json()

    if status_alvo in ("APROVADO", "CONCLUIDO"):
        apr = client.post(
            f"{api_base}/auditorias/{auditoria_id}/aprovar", headers=h_ger, json={}
        )
        apr.raise_for_status()
        auditoria = apr.json()

    if status_alvo == "CONCLUIDO":
        conc = client.post(
            f"{api_base}/auditorias/{auditoria_id}/concluir",
            headers=h_resp,
            json={"contexto_apresentacao": spec["contexto_apresentacao"]},
        )
        conc.raise_for_status()
        auditoria = conc.json()

    return auditoria


def _garantir_anotacoes_demo(
    client: Any,
    api_base: str,
    auditoria_sul: dict[str, Any],
    tokens: dict[str, str],
    ano: int,
) -> None:
    atividades = auditoria_sul["atividades"]
    if not atividades:
        return
    atividade_id = atividades[0]["id"]
    auditoria_id = auditoria_sul["id"]
    url = f"{api_base}/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes"
    h_ger = _bearer(tokens["GER-001"])
    h_aud = _bearer(tokens["AUD-001"])

    resp = client.get(url, headers=h_ger, params={"page": 1, "size": 50})
    resp.raise_for_status()
    if resp.json()["total"] > 0:
        return

    # 1) SANADA
    c1 = client.post(
        url,
        headers=h_ger,
        json={
            "obs_revisor": f"Padronizar período abrangido como 'Jul–Ago/{ano}' no PDF."
        },
    )
    c1.raise_for_status()
    id1 = c1.json()["id"]
    client.post(f"{url}/{id1}/marcar-lida", headers=h_aud).raise_for_status()
    client.patch(
        f"{url}/{id1}/responder",
        headers=h_aud,
        json={"obs_auditor": "Campo atualizado e conferido na prévia do relatório."},
    ).raise_for_status()
    client.post(f"{url}/{id1}/sanar", headers=h_ger).raise_for_status()

    # 2) RESPONDIDA
    c2 = client.post(
        url,
        headers=h_ger,
        json={
            "obs_revisor": "Confirmar se há estorno pendente ou registro no fechamento."
        },
    )
    c2.raise_for_status()
    id2 = c2.json()["id"]
    client.post(f"{url}/{id2}/marcar-lida", headers=h_aud).raise_for_status()
    client.patch(
        f"{url}/{id2}/responder",
        headers=h_aud,
        json={
            "obs_auditor": (
                "Confirmado com a Tesouraria: há estorno parcial de R$ 1.200,00 em trânsito "
                "(protocolo fictício #4418); restante segue em apuração formal."
            )
        },
    ).raise_for_status()

    # 3) ABERTA
    c3 = client.post(
        url,
        headers=h_ger,
        json={
            "obs_revisor": (
                "Anexar termo de contagem assinado pelo responsável local e detalhar "
                "a memória de cálculo da diferença de R$ 2.840,00."
            )
        },
    )
    c3.raise_for_status()


def _garantir_pendencias(
    client: Any,
    api_base: str,
    headers: dict[str, str],
    auditorias: dict[str, dict[str, Any]],
    ano: int,
) -> None:
    resp = client.get(
        f"{api_base}/pendencias", headers=headers, params={"page": 1, "size": 100}
    )
    resp.raise_for_status()
    existentes = {(p["filial_id"], p["descricao"]) for p in resp.json()["items"]}

    specs = [
        {
            "auditoria": auditorias["sul_op"],
            "descricao": "Regularizar diferença apurada no fundo fixo da Unidade Sul.",
            "reincidente": True,
            "atividade_idx": 0,
        },
        {
            "auditoria": auditorias["centro_op"],
            "descricao": "Concluir revisão trimestral de perfis privilegiados no ERP.",
            "reincidente": False,
            "atividade_idx": 3,
            "update": {
                "situacao": "EM_ANDAMENTO",
                "evolucao": "Lista validada pela gestão; aguardando ajuste pela TI.",
            },
        },
        {
            "auditoria": auditorias["norte_est"],
            "descricao": "Implantar checklist de conferência cega no recebimento.",
            "reincidente": False,
        },
        {
            "auditoria": auditorias["leste_fin"],
            "descricao": "Atualizar política de alçadas de desconto comercial.",
            "reincidente": False,
            "update": {
                "situacao": "SOLUCIONADA",
                "auditoria_solucao_id": auditorias["leste_fin"]["id"],
                "data_solucao": f"{ano}-04-02",
            },
        },
    ]

    for spec in specs:
        aud = spec["auditoria"]
        if (aud["filial_id"], spec["descricao"]) in existentes:
            continue
        payload: dict[str, Any] = {
            "descricao": spec["descricao"],
            "reincidente": spec["reincidente"],
        }
        if "atividade_idx" in spec and len(aud["atividades"]) > spec["atividade_idx"]:
            payload["atividade_origem_id"] = aud["atividades"][spec["atividade_idx"]][
                "id"
            ]
        criada = client.post(
            f"{api_base}/auditorias/{aud['id']}/pendencias",
            headers=headers,
            json=payload,
        )
        criada.raise_for_status()
        if "update" in spec:
            upd = client.patch(
                f"{api_base}/pendencias/{criada.json()['id']}",
                headers=headers,
                json=spec["update"],
            )
            upd.raise_for_status()


def _garantir_recuperacoes(
    client: Any,
    api_base: str,
    headers: dict[str, str],
    auditorias: dict[str, dict[str, Any]],
    ano: int,
) -> None:
    resp = client.get(
        f"{api_base}/recuperacoes", headers=headers, params={"page": 1, "size": 100}
    )
    resp.raise_for_status()
    existentes = {(r["auditoria_id"], r["descricao"]) for r in resp.json()["items"]}

    specs = (
        (
            auditorias["centro_op"],
            "24850.00",
            f"{ano}-02-18",
            "Estorno de pagamentos em duplicidade identificados na conciliação.",
        ),
        (
            auditorias["leste_fin"],
            "15200.00",
            f"{ano}-03-25",
            "Recuperação de créditos tributários não aproveitados.",
        ),
        (
            auditorias["norte_est"],
            "8450.00",
            f"{ano}-05-04",
            "Reembolso de avarias de transporte sem registro de ressarcimento.",
        ),
    )

    for aud, valor, data_rec, descricao in specs:
        if (aud["id"], descricao) in existentes:
            continue
        criada = client.post(
            f"{api_base}/auditorias/{aud['id']}/recuperacoes",
            headers=headers,
            json={
                "valor": valor,
                "data_recuperacao": data_rec,
                "descricao": descricao,
            },
        )
        criada.raise_for_status()


def _garantir_planejamento_e_cronograma(
    client: Any,
    api_base: str,
    headers: dict[str, str],
    filiais: dict[str, int],
    usuarios: dict[str, int],
    auditorias: dict[str, dict[str, Any]],
    ano: int,
) -> None:
    metas = (
        (
            "Unidade Centro",
            1,
            1,
            1,
            1,
            "Unidade prioritária de maior volume operacional.",
        ),
        (
            "Unidade Sul",
            1,
            1,
            1,
            0,
            "Acompanhamento trimestral reforçado após ressalvas.",
        ),
        ("Unidade Leste", 1, 0, 1, 1, "Ciclo padrão de três visitas no exercício."),
        ("Unidade Norte", 0, 1, 1, 1, "Reequilíbrio de agenda a partir do T2."),
    )
    for nome, t1, t2, t3, t4, obs in metas:
        resp = client.put(
            f"{api_base}/planejamento-anual/{ano}/filiais/{filiais[nome]}",
            headers=headers,
            json={
                "t1_planejado": t1,
                "t2_planejado": t2,
                "t3_planejado": t3,
                "t4_planejado": t4,
                "observacao": obs,
            },
        )
        resp.raise_for_status()

    cron_resp = client.get(
        f"{api_base}/cronograma",
        headers=headers,
        params={"page": 1, "size": 100, "ano": ano},
    )
    cron_resp.raise_for_status()
    existentes = {
        (c["filial_id"], c["data_inicio_prevista"]) for c in cron_resp.json()["items"]
    }

    visitas = (
        (
            "Unidade Centro",
            "AUD-001",
            "centro_op",
            f"{ano}-02-02",
            f"{ano}-02-06",
            "REALIZADA",
            "Visita concluída dentro do prazo previsto.",
            f"{ano}-02-02",
            f"{ano}-02-06",
        ),
        (
            "Unidade Leste",
            "AUD-002",
            "leste_fin",
            f"{ano}-03-09",
            f"{ano}-03-13",
            "REALIZADA",
            "Escopo financeiro integral validado.",
            f"{ano}-03-09",
            f"{ano}-03-13",
        ),
        (
            "Unidade Norte",
            "AUD-001",
            "norte_est",
            f"{ano}-04-13",
            f"{ano}-04-17",
            "REALIZADA",
            "Inventário cíclico finalizado com plano de ação.",
            f"{ano}-04-13",
            f"{ano}-04-17",
        ),
        (
            "Unidade Sul",
            "AUD-001",
            "sul_op",
            f"{ano}-08-17",
            f"{ano}-08-21",
            "EM_EXECUCAO",
            "Relatório submetido e em revisão gerencial.",
            f"{ano}-08-17",
            f"{ano}-08-21",
        ),
        (
            "Unidade Norte",
            "AUD-001",
            "norte_op",
            f"{ano}-10-19",
            f"{ano}-10-23",
            "PLANEJADA",
            "Visita de encerramento operacional do T4.",
            None,
            None,
        ),
        (
            "Unidade Sul",
            "AUD-002",
            "sul_fin",
            f"{ano}-11-09",
            f"{ano}-11-13",
            "ADIADA",
            "Reagendamento alinhado com a gerência regional.",
            None,
            None,
        ),
    )

    for (
        filial_nome,
        lider_cod,
        aud_key,
        di_p,
        df_p,
        situacao,
        obs,
        di_r,
        df_r,
    ) in visitas:
        filial_id = filiais[filial_nome]
        if (filial_id, di_p) in existentes:
            continue
        criada = client.post(
            f"{api_base}/cronograma",
            headers=headers,
            json={
                "filial_id": filial_id,
                "auditor_lider_id": usuarios[lider_cod],
                "auditoria_id": auditorias[aud_key]["id"],
                "data_inicio_prevista": di_p,
                "data_fim_prevista": df_p,
                "dias_uteis_previstos": 5,
                "observacao": obs,
            },
        )
        criada.raise_for_status()
        if situacao != "PLANEJADA":
            patch_body: dict[str, Any] = {"situacao": situacao}
            if di_r and df_r:
                patch_body["data_inicio_realizada"] = di_r
                patch_body["data_fim_realizada"] = df_r
                patch_body["dias_uteis_realizados"] = 5
            upd = client.patch(
                f"{api_base}/cronograma/{criada.json()['id']}",
                headers=headers,
                json=patch_body,
            )
            upd.raise_for_status()


def popular_demo(
    client: Any,
    *,
    api_base: str,
    admin_identificadores: Sequence[str],
    admin_senha: str,
    demo_senha: str,
    ano: int = 2026,
) -> dict[str, int]:
    """Cria o cenário fictício completo pela API /api/v1 de forma idempotente."""
    base = api_base.rstrip("/")
    token_admin = _login(client, base, admin_identificadores, admin_senha)
    h_admin = _bearer(token_admin)

    tipo_geral_id = _garantir_tipo_geral(client, base, h_admin)
    categorias = _garantir_categorias(client, base, h_admin)
    catalogo = _garantir_catalogo(client, base, h_admin, tipo_geral_id)
    filiais = _garantir_filiais(
        client, base, h_admin, tipo_geral_id, list(catalogo.values())
    )
    usuarios = _garantir_usuarios(client, base, h_admin, demo_senha)

    tokens = {
        spec["codigo"]: _login(
            client, base, [spec["username"], spec["codigo"]], demo_senha
        )
        for spec in USUARIOS_DEMO
    }
    h_ger = _bearer(tokens["GER-001"])

    existentes_aud = _listar_auditorias_por_chave(client, base, h_ger)
    auditorias: dict[str, dict[str, Any]] = {}
    for spec in _specs_auditorias(ano):
        aud = _garantir_auditoria_e_fluxo(
            client,
            base,
            spec,
            filial_id=filiais[spec["filial"]],
            categoria_id=categorias[spec["categoria"]],
            usuarios=usuarios,
            tokens=tokens,
            existentes=existentes_aud,
        )
        auditorias[spec["chave"]] = aud

    _garantir_anotacoes_demo(client, base, auditorias["sul_op"], tokens, ano)
    _garantir_pendencias(client, base, h_ger, auditorias, ano)
    _garantir_recuperacoes(client, base, h_ger, auditorias, ano)
    _garantir_planejamento_e_cronograma(
        client, base, h_ger, filiais, usuarios, auditorias, ano
    )

    return {
        "categorias": len(categorias),
        "catalogo": len(catalogo),
        "filiais": len(filiais),
        "usuarios_demo": len(USUARIOS_DEMO),
        "auditorias": len(auditorias),
    }


def main(argv: Sequence[str] | None = None) -> int:
    _load_dotenv()
    parser = argparse.ArgumentParser(
        description="Popula o SGA local com dados 100% fictícios para demonstração."
    )
    parser.add_argument(
        "--senha-demo",
        default=None,
        help="Senha para os usuários fictícios (padrão: SGA_DEMO_SENHA ou SGA_ADMIN_SENHA).",
    )
    parser.add_argument(
        "--ano",
        type=int,
        default=2026,
        help="Ano de exercício dos dados fictícios (padrão: 2026).",
    )
    args = parser.parse_args(argv)

    ambiente = os.environ.get("ENVIRONMENT", "development").strip().lower()
    if ambiente in AMBIENTES_BLOQUEADOS:
        print(
            "Erro: seed de demonstração bloqueado em ambiente de produção (ENVIRONMENT=production).",
            file=sys.stderr,
        )
        return 1

    admin_senha = os.environ.get("SGA_ADMIN_SENHA", "")
    if not admin_senha:
        print("Defina SGA_ADMIN_SENHA no .env.", file=sys.stderr)
        return 1

    demo_senha = args.senha_demo or os.environ.get("SGA_DEMO_SENHA") or admin_senha
    api_base = os.environ.get("SGA_API_BASE", "http://127.0.0.1:8000/api/v1")
    identificadores = [
        os.environ.get("SGA_ADMIN_USERNAME", "").strip(),
        os.environ.get("SGA_ADMIN_CODIGO", "").strip(),
        "admin.inicial",
        "ADM-001",
    ]

    with httpx.Client(timeout=30.0) as client:
        resumo = popular_demo(
            client,
            api_base=api_base,
            admin_identificadores=identificadores,
            admin_senha=admin_senha,
            demo_senha=demo_senha,
            ano=args.ano,
        )

    print(
        "Cenário fictício pronto: "
        f"{resumo['filiais']} unidades, {resumo['categorias']} categorias, "
        f"{resumo['catalogo']} atividades no catálogo, {resumo['usuarios_demo']} usuários demo "
        f"e {resumo['auditorias']} auditorias (com revisão item a item, pendências, "
        "recuperações, planejamento anual e cronograma)."
    )
    print(
        "Usuários fictícios criados (senha definida por SGA_DEMO_SENHA/SGA_ADMIN_SENHA): "
        "rafael.monteiro (MANAGER), camila.ferreira (AUDITOR), lucas.andrade (AUDITOR)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
