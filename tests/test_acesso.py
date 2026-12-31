"""CAPA 1 do acesso à tela em linha: assinatura do IAP, limite por pessoa e identidade da tela."""
import datetime as dt

import pytest

pytest.importorskip("streamlit")
from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402
from google.auth import crypt, jwt  # noqa: E402
from google.oauth2 import id_token  # noqa: E402

from gcp import perguntar as nuvem  # noqa: E402
from tela import acesso  # noqa: E402

AUD = "/projects/1/locations/southamerica-east1/services/passageiro-tela"


def par():
    chave = ec.generate_private_key(ec.SECP256R1())
    publica = chave.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    privada = chave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption())
    return crypt.ES256Signer.from_string(privada, "k1"), publica


@pytest.fixture
def assinar(monkeypatch):
    monkeypatch.setenv("IAP_AUDIENCIA", AUD)
    boa, publica = par()
    monkeypatch.setattr(id_token, "_fetch_certs", lambda *a, **k: {"k1": publica})
    agora = int(dt.datetime.now(dt.timezone.utc).timestamp())

    def f(chave=boa, **troca):
        dados = {"iss": "https://cloud.google.com/iap", "aud": AUD, "email": "Eu@Exemplo.com", "iat": agora - 5, "exp": agora + 300, **troca}
        return {"X-Goog-Iap-Jwt-Assertion": jwt.encode(chave, dados).decode()}
    f.agora = agora
    return f


def test_aceita_so_a_assinatura_do_iap(assinar):
    assert acesso.pessoa(assinar()) == "eu@exemplo.com"


@pytest.mark.parametrize("caso", ["sem", "forjado", "outra_chave", "outro_servico", "outro_emissor", "vencido"])
def test_recusa_o_resto(assinar, caso):
    cab = {"sem": {}, "forjado": {"X-Goog-Authenticated-User-Email": "accounts.google.com:eu@exemplo.com"}, "outra_chave": assinar(par()[0]),
           "outro_servico": assinar(aud=AUD + "x"), "outro_emissor": assinar(iss="https://exemplo.com"),
           "vencido": assinar(iat=assinar.agora - 900, exp=assinar.agora - 300)}[caso]
    with pytest.raises(acesso.SemAcesso):
        acesso.pessoa(cab)


def test_limite_por_pessoa_e_por_dia():
    x = acesso.Limite(2)
    assert [x.usar("a"), x.usar("a"), x.usar("a"), x.usar("b")] == [True, True, False, True]
    x.dia = "2020-01-01"
    assert x.usar("a")
    assert all(acesso.Limite(0).usar("a") for _ in range(50))


def test_o_agente_nao_recebe_o_email():
    assert "eu" not in acesso.codigo("eu@exemplo.com") and len(acesso.codigo("eu@exemplo.com")) == 16


def test_na_nuvem_usa_a_conta_da_tela(monkeypatch):
    monkeypatch.setenv("AGENTE_URL", "https://agente.exemplo")
    monkeypatch.setattr(id_token, "fetch_id_token", lambda req, aud: f"doc para {aud}")
    monkeypatch.setattr(nuvem, "gcloud", lambda *a: pytest.fail("não há gcloud na nuvem"))
    assert nuvem.conectar() == ("https://agente.exemplo", "doc para https://agente.exemplo")


@pytest.mark.parametrize("regiao", ["us-east1", "us-central1"])
def test_neste_pc_a_regiao_sai_da_variavel(monkeypatch, regiao):
    pedidos = []
    monkeypatch.delenv("AGENTE_URL", raising=False)
    monkeypatch.setenv("REGIAO", regiao)
    monkeypatch.setattr(nuvem, "gcloud", lambda *a: pedidos.append(a) or "x")
    nuvem.conectar()
    assert f"--region={regiao}" in pedidos[0]
