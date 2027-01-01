"""CAPA 1 da revisão semanal (spec 005). Sem rede."""
import json

from gcp import revisar_sinais as rs


def regs(status, n, origem="pessoa", segundos=5.0):
    return [{"status": status, "tema": "nenhum" if status == "sem_regra" else "assistencia", "origem": origem, "segundos": segundos}] * n


def test_so_contam_as_pessoas():
    r = rs.resumir(regs("ok", 20) + regs("precisa_revisao", 50, origem="teste", segundos=99))
    assert r["pedidos"] == 20 and r["passaram"] == [] and r["valores"]["mediana_segundos"] == 5


def test_com_poucos_dados_nao_ha_veredito():
    r = rs.resumir(regs("precisa_revisao", rs.MINIMO - 1))
    assert r["passaram"] is None and "PASSOU" not in rs.mostrar(r) and "ainda não dá" in rs.mostrar(r)


def test_avisa_o_que_passou_e_o_que_fazer():
    r = rs.resumir(regs("ok", 12, segundos=11) + regs("sem_regra", 7, segundos=11) + regs("precisa_revisao", 1))
    assert r["passaram"] == ["sem_regra", "mediana_segundos"]   # 35 %, 5 % exatos não passam, 11 s
    assert rs.LIMITES["sem_regra"][2] in rs.mostrar(r)


def test_sem_pedidos():
    assert "Nenhum pedido" in rs.mostrar(rs.resumir([]))


def test_filtro_sem_espacos(monkeypatch):
    pedidos = []
    monkeypatch.setattr(rs, "gcloud", lambda *a: pedidos.append(a) or json.dumps([{"jsonPayload": regs("ok", 1)[0]}]))
    assert len(rs.ler_registros(7)) == 1 and not any(" " in x for x in pedidos[0])
