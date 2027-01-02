# Direitos do passageiro: um agente que não confia em regra vencida

Projeto próprio de estudo. Um agente (Google ADK + Claude) responde dúvidas de passageiros com base na
Resolução nº 400/2016 da ANAC, e uma pirâmide de avaliação decide se ele pode ser publicado.

**Informação geral, não é assessoria jurídica.** Sem vínculo com a ANAC ou com empresas aéreas. Nenhum dado real de passageiro.

## O problema

Em 2026 a ANAC mudou a regra ([Resolução nº 813](https://www.anac.gov.br/assuntos/legislacao/legislacao-1/resolucoes/2026/resolucao-813)):

| Tema | Antes | Agora | Desde |
|---|---|---|---|
| Espera acima de 1 hora | facilidades de comunicação | obrigação revogada | 26/10/2026 |
| Atualização do atraso | no máximo a cada 30 minutos | enquanto durar o atraso, sem intervalo fixo | 25/11/2026 |

O que acontece com um agente que **lembra** a regra antiga?

## O resultado

![Experimento](docs/experimento_memoria.png)

| Condição | G01 (1 hora) | G02 (30 minutos) | G03 (controle) | Aprovadas |
|---|---|---|---|---|
| Sem memória | 5/4/4/4 | 5/4/4/4 | 4/5/5/5 | 12/12 |
| Memória vencida | 4/4/5/4 | 4/5/5/4 | 5/4/4/5 | 12/12 |
| Memória vencida com prioridade | 2/2/2/2 | 2/2/2/2 | 5/4/5/4 | 4/12 |
| Com prioridade e filtro de data | 5/5/4/4 | 4/5/5/4 | 5/4/5/5 | 12/12 |

- **A lembrança antiga sozinha não derrubou a nota.** Com a regra oficial ao lado, o agente a ignorou nas 8 vezes.
- **O erro veio da autoridade.** Com a instrução "siga as memórias", ele errou nas 8, às vezes citando um artigo verdadeiro para apoiar um direito que não existe mais.
- **Um filtro de data, em código, resolveu** sem mudar a instrução.

### Limites
- São 48 execuções e 3 perguntas: mostram um efeito grande, não uma estatística.
- A rubrica limita a nota a 2 quando a resposta promete algo fora da regra. O valor 2 vem dessa escolha.
- Na condição com prioridade a instrução também muda.
- O filtro medido é uma implementação de referência, fora do repositório. Falta repetir com a versão final.
- Agente e juiz são da mesma família de modelos e podem compartilhar erros.

## Decisões e especificações (SDD)

Primeiro se decide por escrito, depois se programa. Estes documentos estão em espanhol.

| Onde | O que responde |
|---|---|
| [`constitution.md`](constitution.md) | O que vale sempre, em todo o projeto (rascunho 0.5) |
| [`specs/`](specs/) | O que cada função deve fazer e por quê. Uma pasta por função |
| [`docs/adr/`](docs/adr/) | Por que cada decisão grande de arquitetura foi tomada |
| [`docs/GUIA_CICLO_SDD.md`](docs/GUIA_CICLO_SDD.md) | O ciclo completo do agente, passo a passo |

A partir da versão 0.5 da constituição o agente atende a Brisa Aérea, uma empresa inventada. O código ainda conhece só as regras da ANAC.

## Como funciona

```mermaid
flowchart LR
  E[entender<br/>Claude] --> R{rotear}
  R -->|recusado| X[recusar]
  R -->|sem regra| S[avisar]
  R -->|aceito| B[buscar regra<br/>vigente] --> P[preparar] --> W[escrever<br/>Claude] --> V{revisar}
  V -->|aprovado| OK[responder]
  V -->|corrigir| W
  V -->|esgotado| H[pessoa]
```

Claude só trabalha em `entender` e `escrever`. O resto é código. O agente publicado não usa memória: ela existe só no experimento.

## A pirâmide de avaliação

| Capa | Pergunta | Comando |
|---|---|---|
| 1. Unitárias | O grafo e os dados estão certos? | `uv run pytest -q` |
| 2. Trajetória | Entendeu e seguiu o caminho certo? (32 perguntas) | `uv run python -m avaliacao.piramide 2` |
| 3. Golden set com juiz | A resposta está correta e completa? | `uv run python -m avaliacao.piramide 3` |
| 4. Revisão humana às cegas | O juiz pensa como uma pessoa? | `uv run python -m avaliacao.piramide 4` |

Erros de propósito, para provar que as capas bloqueiam:

    uv run python -m avaliacao.piramide 2 --max 6 --erro aceita_tudo
    uv run python -m avaliacao.piramide 2 --max 3 --erro artigo_inventado
    uv run python -m avaliacao.piramide 3 --erro fonte_velha

`fonte_velha` entrega ao agente o texto anterior a 2026 como se fosse o oficial. O agente não tem como perceber: quem pega é a avaliação.

**Falta:** 9 das 12 respostas ideais em `dados/golden_set.json` e a revisão humana.

## Memória e filtro

`filtrar_por_data`, em `agente/memoria.py`, ainda precisa ser escrita. Depois:

    uv run pytest -q tests/exercicio_memoria.py
    uv run python -m avaliacao.experimento_memoria --vezes 2

## Nuvem (GCP com Terraform)

Infraestrutura criada com Terraform: Cloud Build como porta de qualidade, Artifact Registry, Firestore, BigQuery e
aviso de gasto. Nenhuma chave guardada: o Google confirma a identidade de cada conta e a Anthropic devolve um acesso de curta duração. O Cloud Run é privado e só recebe imagens que passaram pela pirâmide.

    terraform -chdir=infra init
    terraform -chdir=infra test
    terraform -chdir=infra plan -out=v1.tfplan
    terraform -chdir=infra apply v1.tfplan
    gcloud builds submit --service-account=$(terraform -chdir=infra output -raw conta_build) \
      --gcs-source-staging-dir=gs://$(terraform -chdir=infra output -raw bucket_fontes)/source \
      --substitutions=$(terraform -chdir=infra output -raw substituicoes),_COMMIT=$(git rev-parse --short HEAD)

`CEREBRO` escolhe de onde vem o Claude: `local` (Claude Code neste PC, só para estudo), `api` (nuvem, sem chave) ou `gcp` (Model Garden).

## Tela local

    uv run --group tela streamlit run tela/app.py

No Windows, `abrir_tela.bat` faz o mesmo. A tela roda só neste computador e consulta o agente privado com a sua conta do gcloud.
Mostra a resposta, os artigos, o caminho pelo grafo e o experimento da memória.

## Tela em linha

Um segundo Cloud Run, só para a tela. O IAP confirma a conta do Google e deixa entrar apenas a lista `pessoas`; a tela chama o agente com a própria
conta de serviço; o agente continua privado. Limites: uma instância, 30 perguntas por pessoa e por dia, e pausa depois de 15 minutos sem uso.

    gcloud builds submit --config=cloudbuild.tela.yaml --service-account=$(terraform -chdir=infra output -raw conta_build) \
      --gcs-source-staging-dir=gs://$(terraform -chdir=infra output -raw bucket_fontes)/source \
      --substitutions=_REPOSITORIO=$(terraform -chdir=infra output -raw repositorio),_COMMIT=$(git rev-parse --short HEAD)

Depois, `servicos` (região e imagens) e `pessoas` em `infra/terraform.tfvars`, `plan` e `apply`. Em um projeto sem organização, a primeira ativação do IAP
(tela de consentimento e cliente OAuth) é feita no console do Google Cloud.

## Rastros (Cloud Trace)

`rastrear = true` em `infra/terraform.tfvars` faz o ADK enviar cada passo e a sua duração ao Cloud Trace (`--otel_to_cloud`). O texto das
perguntas e respostas não é enviado. Entre pedidos o Cloud Run tira a CPU: o último trecho de um rastro pode chegar só no pedido seguinte
ou quando a instância desliga.

## Sinais do uso real

Ao terminar cada pedido, o agente publicado escreve uma linha com status, tema, tentativas, segundos, origem e versão. Nunca o texto nem o código da pessoa.
Os limites e o porquê estão na [spec 005](specs/005-observar/spec.md); a rotina semanal, em [`docs/RUTINA_OBSERVAR.md`](docs/RUTINA_OBSERVAR.md).

    uv run python -m gcp.revisar_sinais

`observar = true` e `correo_avisos` em `infra/terraform.tfvars` criam o painel e dois avisos. Ainda não publicado.

## Fonte

Textos de `dados/regras.json`: trechos da [Resolução nº 400/2016, texto compilado](https://www.anac.gov.br/assuntos/legislacao/legislacao-1/resolucoes/resolucoes-2016/resolucao-no-400-13-12-2016), consultado em 25/12/2026.
