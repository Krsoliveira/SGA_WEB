from uuid import uuid4

from app.domain.abertura_relatorio import atividade_eh_avulsa


def test_atividade_avulsa_sem_referencia_catalogo() -> None:
    assert atividade_eh_avulsa(catalogo_atividade_id=None, catalogo_atividade_uuid=None) is True
    assert atividade_eh_avulsa(catalogo_atividade_id=1, catalogo_atividade_uuid=uuid4()) is False
