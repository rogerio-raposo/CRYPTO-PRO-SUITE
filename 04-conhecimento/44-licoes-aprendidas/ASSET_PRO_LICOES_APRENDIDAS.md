# Asset PRO — Registro vivo de lições aprendidas

**Status:** documento vivo de conhecimento e orientação operacional — **não normativo**  
**Escopo:** Asset PRO — Metodologia Geral; reutilização como referência no CRYPTO PRO SUITE e em projetos similares  
**Primeira consolidação:** 2026-12-31 (Recife) | **Base histórica:** CP01–CP111  
**Responsabilidade de manutenção:** durante o desenvolvimento, agente responsável pelo domínio; proprietário decide mudanças materiais de escopo/governança nas instâncias existentes.  
**Fonte de verdade:** repositório canônico; o registro não substitui políticas, especificações, Decision Records, Freshness Gate ou checkpoints.

## Finalidade e forma de uso

Este documento recupera problemas, dilemas, impasses, falhas, decisões de desenho, limitações de ferramentas e soluções ou tratamentos adotados no Asset PRO. Sua finalidade é evitar retrabalho, transferir aprendizado e reduzir intermediação manual sem relaxar controles essenciais. Não é uma lista de regras universais: diferenciar solução comprovada, tratamento aceito sob limites, proposta/atividade pendente e causa não determinada.

**Antes de diagnosticar um problema novo ou recorrente:**

1. Verificar o [ponteiro de continuidade do Asset PRO](../../archive/handoffs/asset/README.md), Freshness Gate e autorizações pertinentes; consultar a busca rápida e a seção temática pertinente deste registro.
2. Se já houver tratamento aplicável, confirmar as pré-condições e a validade atual das ferramentas, evidência e escopo; reutilizar o procedimento comprovado. Não repetir operações concluídas.
3. Se o tratamento não se aplicar ou houver falha inédita, identificar camada, sintomas, efeitos externos e hipóteses; testar a menor contraprova segura (preferencialmente offline), preservar evidências e não inferir causa sem demonstração.
4. Se houver mudança material de método, permissão, risco ou autorização, recorrer à decisão canônica aplicável. Se não houver, executar dentro da autorização existente; evitar microgates.
5. Depois de resolver, verificar ou interromper o caso, atualizar a entrada existente ou acrescentar nova lição, citando o registro técnico/checkpoint/decisão que a sustenta. Não expor segredos, preços privados, dados de terceiros ou identificadores desnecessários.

## Busca rápida por sintomas

| Sintoma ou dilema | Lição |
|---|---|
| Neon não gera a primeira senha SQL / Reset password | [LL-027](#ll-027) |
| GitHub Actions QUEUED / waiting for runner | [LL-048](#ll-048) |
| Workflow PASS, seleção metodológica INCONCLUSIVE | [LL-056](#ll-056) |
| workflow_dispatch / environment bloqueia branch | [LL-047](#ll-047) |
| GitHub recusa salvar novo environment | [LL-053](#ll-053) |
| Precheck PASS, role stage FAIL sem causa visível | [LL-054](#ll-054) |
| HTTP 403 no S3 | [LL-025](#ll-025) |
| ARCHIVE_TIMESTAMP / fechamento impossível | [LL-043](#ll-043) |
| Nova anomalia após corrigir uma anterior | [LL-044](#ll-044) |
| OSError errno 9 / Bad file descriptor | [LL-042](#ll-042) |
| SQLSTATE 42601 / neondb inexistente | [LL-038](#ll-038) |
| UNCLASSIFIED_FAILURE antes de claim / seed | [LL-033](#ll-033) |
| Timeout de grid / custo de processamento | [LL-010](#ll-010) |
| Limite de uso ou conversa interrompida | [LL-049](#ll-049) |
| Cegamento de revisão / identidade em JSON | [LL-013](#ll-013) |
| Procedimento já homologado / retrabalho | [LL-001](#ll-001) |
| Controles complexos / aprovações repetidas | [LL-008](#ll-008) |
| Desvio de trajetória / confusão entre etapa intermediária e objetivo | [LL-057](#ll-057) |
| Proteção do corpus de entrada / S3 write | [LL-031](#ll-031) |
| RecursionError / matching cronológico | [LL-020](#ll-020) |
| Gaps, ilhas, suportes insuficientes | [LL-045](#ll-045) |

## Índice por tema

- [Continuidade, governança e arquitetura funcional](#governanca) — LL-001 a LL-009, LL-057
- [Metodologia experimental, qualidade científica e revisão humana](#metodologia) — LL-010 a LL-022
- [Ferramentas, ambiente, infraestrutura e credenciais](#infraestrutura) — LL-023 a LL-039
- [Aquisição, Data Feed e integridade dos dados](#dados) — LL-040 a LL-046
- [GitHub Actions, evidência e recuperação operacional](#execucao) — LL-047 a LL-054

## Catálogo de lições

Cada lição contém a situação, a resposta registrada, a aprendizagem reutilizável, o estado e fontes documentais. O estado corresponde à **base CP111 e atualizações posteriores explicitadas**, não deve ser interpretado como condição atual de infraestrutura ou autorização; consultar sempre o ponteiro vigente.

<a id="governanca"></a>

## Continuidade, governança e arquitetura funcional

### LL-001

**Memória não é autoridade** — *Aplicado*

- **Situação:** Decisões históricas, propostas e regras de outros módulos podem ser confundidas quando uma conversa é retomada após interrupção.
- **Tratamento / resultado:** Consultar o repositório canônico, RH/SRC/MRT/RPD, template, ponteiro único e checkpoint vigente; comparar refs no Freshness Gate. CP01 tinha prompt próprio, CP02/03 centralizaram-no no README e preservaram snapshots imutáveis.
- **Lição reutilizável:** Pesquisar documentos e lições antes de reconstruir ou retestar; citar a autoridade e distinguir vigente, superado, proposto, adiado e indeterminado. Corrigir por novo registro, nunca sobrescrever silenciosamente CP.
- **Evidência:** [CP01](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP01.md), [CP02](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP02.md), [CP03](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP03.md), [CP04](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP04.md), [CP41](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP41.md), [CP52](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP52.md), [CP95](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP95.md), [CP110](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP110.md), [CP111](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP111.md).

### LL-002

**Fronteiras de módulos e escopo** — *Aplicado*

- **Situação:** Risco de duplicar análise macro/institucional no Asset, confundir Ranking com análise individual, importar regras Microcaps ou transformar suporte à decisão em decisão automática.
- **Tratamento / resultado:** Asset PRO concentra análise técnica individual; Capital Rotation fornece contexto sistêmico, Data Feed fornece dados, Ranking compara ativos, CSE integra evidências. Escopo crypto-only; regras Microcaps específicas não foram transferidas.
- **Lição reutilizável:** Definir proprietário de cada responsabilidade e contrato upstream/downstream; não reproduzir inteligência existente nem generalizar regras locais sem decisão.
- **Evidência:** [CP01](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP01.md), [CP05](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP05.md), [CP06](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP06.md), [CP52](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP52.md), [CP95](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP95.md).

### LL-003

**Contexto de mercado sem veto automático** — *Decisão conceitual*

- **Situação:** BTC/ETH como proxy fixo confundiria rotação, regime e força relativa individual; divergência pode ser idiossincrática.
- **Tratamento / resultado:** CSM consome prioritariamente Capital Rotation; CSM Lite deliberadamente limitado. Systemic Alignment preserva diferentes estados; não veta nem confirma automaticamente cenário.
- **Lição reutilizável:** Separar evidência de contexto e evidência decisiva, explicitar divergência e dados insuficientes; revisar rotação intra-cripto no módulo upstream se necessário.
- **Evidência:** [CP01](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP01.md), [CP05](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP05.md).

### LL-004

**Constructos e indicadores: expansão versus entrega** — *Decisão conceitual*

- **Situação:** Risco de adicionar scores/indicadores/pesos indiscriminadamente, tratar terminologia SMC ou Fibonacci como prova, somar volume spot/derivativos ou de várias venues sem semântica.
- **Tratamento / resultado:** D1–D5 e evidências com funções definidas; sem média ponderada inicial; hard gates não compensatórios, divergência como flag, Fibonacci confluência e não suporte autônomo. CP05 encerrou expansão conceitual para operacionalizar P0/P1.
- **Lição reutilizável:** Só acrescentar complexidade por ganho demonstrado. Preservar hipótese concorrente, dados/venue e limitações, não monetizar aprovação técnica em previsão determinística.
- **Evidência:** [CP01](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP01.md), [CP05](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP05.md).

### LL-005

**Separar invalidação de mercado, indisponibilidade e timing** — *Decisão conceitual*

- **Situação:** Sinal deteriorado, dado faltante, setup tardio ou hipótese resolvida não representam automaticamente invalidação técnica ou stop operacional.
- **Tratamento / resultado:** Lifecycle e gates explícitos; Confirmed Swing sem repaint, evidência decisiva insuficiente gera suspensão/INDETERMINATE; timing/Extended/Lapsed/Resolved separados; falha de hard gate não é compensada.
- **Lição reutilizável:** Definir estados falsificáveis, transições, momento causal e razão de abstenção antes de operacionalizar.
- **Evidência:** [CP01](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP01.md), [CP05](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP05.md).

### LL-006

**Congelamento e concorrência entre repositórios** — *Aplicado*

- **Situação:** Data Feed e Asset evoluem simultaneamente, com risco de alterar baseline, dados ou critérios depois de ver resultados.
- **Tratamento / resultado:** Suite é dona de especificações, validação e Decision Records; Data Feed, de aquisição e normalização. Branches isoladas, manifests versionados, identidades de código/dados e Design Freeze distinto de Execution Freeze. P0 PASS não autorizou P1 automaticamente.
- **Lição reutilizável:** Pin de commits, blobs e SHA-256; comparar diferenças e separar preparação de execução formal. Não comprometer outros trabalhos no Data Feed nem promover resultados experimentais automaticamente.
- **Evidência:** [CP06](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP06.md), [CP07](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP07.md), [CP08](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP08.md), [CP09](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP09.md), [CP10](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP10.md), [CP11](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP11.md), [CP30](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP30.md), [CP31](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP31.md).

### LL-007

**Autonomia operacional versus isolamento da memória** — *Aplicado com limites*

- **Situação:** Conectores não cobrem todas as operações; navegador pode ser indisponível; experimento de memória exclusiva relatou perda de capacidade operacional.
- **Tratamento / resultado:** CP41 aprovou memória padrão enquanto necessária, isolamento procedimental, conector/API primeiro, navegador para lacunas e ambiente de execução/Codex quando adequado; intervenção humana só quando necessária.
- **Lição reutilizável:** Não confundir isolamento procedimental com isolamento técnico. Não inferir causalidade exclusiva da indisponibilidade do navegador nem mover/excluir conversas sem autorização. Reavaliar só com necessidade material.
- **Evidência:** [CP32](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP32.md), [CP35](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-26_CP35.md), [CP37](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-27_CP37.md), [CP41](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP41.md).

### LL-008

**Controles proporcionais: autoridade independente versus entrega** — *Adiado com decisão vigente*

- **Situação:** Autoridade criptográfica externa, mailbox e cápsula de ativação custaram vários passos, novo repo/Codespace e PAT; prova de custódia não prova autoria humana.
- **Tratamento / resultado:** CP76 aprovou adiar autoridade independente, preservando recursos e evidências; CP77 integrou arquitetura simplificada: proprietário como raiz de confiança, registro canônico de autorização, claim único, isolamento, verificador, signer runtime, CAS e recuperação.
- **Lição reutilizável:** Separar validade científica, controles operacionais necessários e controles pré-comerciais. Não reabrir sem mudança material de risco; não duplicar aprovações por etapa. Risco admin confiável é explicitamente limitado ao desenvolvimento.
- **Evidência:** [CP52](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP52.md), [CP70](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP70.md), [CP71](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP71.md), [CP72](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP72.md), [CP73](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP73.md), [CP74](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP74.md), [CP75](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP75.md), [CP76](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP76.md), [CP77](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP77.md).

### LL-009

**POLÍTICA Free e custo de controles** — *Aplicado*

- **Situação:** Verificação de orçamento a cada microetapa gerava retrabalho; ausência de pagamento declarada não implica franquia operacional infinita.
- **Tratamento / resultado:** CP49 aprovou Neon Free durante desenvolvimento e backup complementar; CP89 registrou ausência de meio de pagamento informada pelo proprietário e redução de verificações financeiras redundantes, preservando contratos executáveis e checks de capacidade.
- **Lição reutilizável:** Reusar evidências válidas; reavaliar cotas após mudança material, alerta/erro, carga maior ou renovação relevante. Não contratar/upgrade automaticamente. Cotas podem suspender operações mesmo sem cobrança.
- **Evidência:** [CP33](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP33.md), [CP49](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP49.md), [CP50](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP50.md), [CP54](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP54.md), [CP58](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP58.md), [CP70](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP70.md), [CP73](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP73.md), [CP89](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP89.md), [CP108](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP108.md), [CP110](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP110.md).

### LL-057

**Aderência ao objetivo aprovado, além da continuidade operacional** — *diretriz aprovada; aplicação continuada necessária*

- **Situação:** A avaliação D1 CP179 foi desviada por antecipação de planejamento de amostragem (CP184, corrigido CP185) e, posteriormente, por antecipação de proposta sucessora após diagnóstico dirigido (CP188). A evidência intermediária permanecia válida, mas a etapa concluída foi confundida com a condição de concluir a avaliação superior. O proprietário precisou corrigir o encaminhamento.
- **Tratamento / resultado:** CP189 preserva CP188 e torna CP179 referência permanente, com lacunas explícitas e pausa. A decisão transversal de 2027-01-02 institui o [Protocolo de Controle de Aderência ao Objetivo](../../01-governanca/CPS_PROTOCOLO_CONTROLE_ADERENCIA_AO_OBJETIVO.md), integrado ao template canônico.
- **Lição reutilizável:** identificar finalidade, escopo aprovado, condições de conclusão, pendências, evidência e contribuição da próxima entrega. Conclusão técnica ou diagnóstica não equivale a objetivo superior concluído. Prosseguir autonomamente dentro da autorização; corrigir desvio, guardar oportunidade futura em backlog e obter deliberação antes de mudança material. Não criar microgates ou novo sistema de governança, não invalidar evidência válida nem reabrir testes por mera mudança documental. A diretriz reduz risco de recorrência, não prova que todo desvio futuro será impedido.
- **Evidência:** [CP185](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-02_CP185.md), [CP188](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-02_CP188.md), [CP189](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-02_CP189.md), [registro permanente CP179](ASSET_PRO_ACOMPANHAMENTO_PERMANENTE_CP179.md).

<a id="metodologia"></a>

## Metodologia experimental, qualidade científica e revisão humana

### LL-010

**Timeout não é falha científica** — *Resolvido no escopo*

- **Situação:** D1-001 DEV: grids M2/4h e M3-MEDIAN_TR/4h excederam 90 minutos.
- **Tratamento / resultado:** Partição por ativo no run de recuperação 37131101083; oito partições PASS e agregação PASS; critérios, código analítico e dados congelados preservados.
- **Lição reutilizável:** Dividir trabalho equivalente de forma determinística; registrar partições e resultados, sem eliminar casos por custo de execução ou confundir erro operacional com reprovação.
- **Evidência:** [CP11](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP11.md), [CP12](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP12.md).

### LL-011

**Revisões prospectivas do Design Freeze** — *Aplicado*

- **Situação:** Regras de gaps, warm-up, quantis, adjacência, seleção e sequência formal precisaram ser esclarecidas antes das saídas.
- **Tratamento / resultado:** D1-001: revisões 01–03 aprovadas antes de resultados formais: ilhas sem interpolação, Type-7, adjacência integral, referência DEV e revisão determinística; invariância de prefixo, restart e determinismo testados.
- **Lição reutilizável:** Alteração semântica exige clarificação/registro antes da fase independente. Separar defeito de implementação de mudança no protocolo.
- **Evidência:** [CP10](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP10.md), [CP11](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP11.md).

### LL-012

**Revisão por um único humano e evidência subjetiva** — *Aplicado com limites*

- **Situação:** Não havia segundo revisor; interpretação de Price Action pode ser difícil, e a inspeção por IA não substitui avaliação humana.
- **Tratamento / resultado:** Single-human-reviewer: 32/32 DEV, 32 VAL, 8 HOLDOUT; sete questões canônicas Q1–Q7, adjudicação com critérios reproduzíveis; subjetividade não é única base de rejeição ou aceite. PDF candles, CSV com ponto e vírgula, manifesto e aliases separados.
- **Lição reutilizável:** Fornecer instruções claras e pacote verificável; não treinar revisor com respostas esperadas, não tratar IA como segundo humano ou ausência de evidência como erro automaticamente.
- **Evidência:** [CP12](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP12.md), [CP13](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP13.md), [CP14](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP14.md), [CP15](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP15.md), [CP16](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP16.md), [CP17](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP17.md), [CP29](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP29.md), [CP93](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP93.md).

### LL-013

**Blinding e identidade do pacote de revisão** — *Resolvido no escopo offline; validação conectada pendente D1-002*

- **Situação:** D1-001 precisou corrigir pacote cego. O hash do resumo completo mudou mesmo com cálculo causal inalterado; artefato antigo 404.
- **Tratamento / resultado:** Reprodução offline nos dois commits pinados; somente campo hash do review mudou, demais campos e hash causal iguais. CP15 registrou limite do artefato indisponível. CP103 descobriu vazamento aninhado profile_id/method/volatility_ref e corrigiu projeções com allowlist.
- **Lição reutilizável:** Testar fronteira de entrega, não só metadados de topo. Manter replay privado intacto; omitir buffer interno e aliases reais, verificar hash e rejeitar representação rehashed que vaze identidade. Não alegar reprodução de artefato desaparecido.
- **Evidência:** [CP12](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP12.md), [CP15](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP15.md), [CP93](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP93.md), [CP103](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP103.md).

### LL-014

**Omissão amostral legítima no HOLDOUT** — *Resolvido no escopo*

- **Situação:** VAL reduziu 18 perfis a dois, um por timeframe; nenhum par para maior discordância, apesar de objetivo amostral de 16 casos.
- **Tratamento / resultado:** CP15 aprovou NO_ELIGIBLE_CASE para discordância e mediana cronológica causal (mediana inferior se par), oito casos máximo. Pairwise NOT_APPLICABLE, não PASS. Identidade inferível apesar dos aliases; revisão diagnóstica.
- **Lição reutilizável:** Não inventar comparador, completar amostra com candidatos excluídos ou substituir critério após acesso; registrar inviabilidade e preservar causalidade.
- **Evidência:** [CP13](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP13.md), [CP14](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP14.md), [CP15](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP15.md), [CP16](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP16.md), [CP17](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP17.md).

### LL-015

**Invariantes estruturais e ambiguidade intrabar** — *Aplicado*

- **Situação:** Processamento intrabar aumenta swings, mas OHLC não estabelece sequência intrabar unívoca; aparente reversão direta pode conter TRANSITION no mesmo timestamp.
- **Tratamento / resultado:** Diagnóstico M3 em D1-001: mais swings e AMBIGUOUS_INTRABAR_SEQUENCE; não acionou P1-REVISE; close-confirmation permaneceu. Revisão confirmou transição intermediária em caso aparentemente anômalo.
- **Lição reutilizável:** Separar timestamp de extremum e confirmação, não usar futura barra ou sequência intrabar inventada; contraprova precisa reproduzir regra violada, não apenas impressão visual.
- **Evidência:** [CP05](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP05.md), [CP11](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP11.md), [CP12](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP12.md).

### LL-016

**P1-REVISE não é P1-FAIL** — *Resolvido como decisão; investigação metodológica continua*

- **Situação:** D1-001: 18 DEV, 16 excluídos na VAL por regras congeladas, dois no HOLDOUT; nenhum homologado, apesar de zero hard blockers e review sem defeito reproduzível.
- **Tratamento / resultado:** M1/4h excedeu recorrentemente EventDensity.RECLAIM (BTC/SOL); M3/1d ConfirmationDelayMedian (ETH/XRP); fences aplicadas estritamente. Encerrado P1-REVISE; não relaxar critérios depois da fase independente.
- **Lição reutilizável:** Separar aceitação, revisão e inviabilidade; hipótese de materialidade prática a estudar prospectivamente. Não retunar com Holdout nem reutilizar período conhecido como confirmatório.
- **Evidência:** [CP12](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP12.md), [CP13](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP13.md), [CP14](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP14.md), [CP17](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP17.md), [CP18](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP18.md).

### LL-017

**Estabilidade não é utilidade; separar detector e estrutura** — *Decisão e implementação experimental; não homologada*

- **Situação:** Bandas DEV podem estabilizar método que quase não identifica regimes (M3 100% INDETERMINATE em seis segmentos); todos os 18 representantes compartilhavam q=.25,b=0,m=2.
- **Tratamento / resultado:** Pós-mortem e novo D1-002: quatro dimensões não compensatórias, fixtures com trajetória conhecida, abstinência legítima vs cobertura, triagem separada de 114 detectores e até 324 perfis integrados; novos períodos confirmatórios congelados prospectivamente.
- **Lição reutilizável:** Não usar retorno econômico como ground truth estrutural, não selecionar por score compensatório. Integridade, adequação funcional, robustez e materialidade devem ser demonstradas separadamente.
- **Evidência:** [CP18](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP18.md), [CP19](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP19.md), [CP20](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP20.md), [CP21](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP21.md), [CP22](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP22.md), [CP92](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP92.md).

### LL-018

**Semântica especial de BREACH/RECLAIM** — *Resolvido no escopo testado*

- **Situação:** S6: referência RANGE rompida deixava de emitir RECLAIM; protected swing wick-only sem BREACH e retorno sem RECLAIM; regra de retenção ambígua (CP23).
- **Tratamento / resultado:** CL01 aprovada exclusivamente D1-002; lifecycle explícito, buffer congelado, supressão de duplicatas, reset por gap. 144 sequências de lifecycle e 1.728 provas integradas, nenhum evento anterior removido; adições esperadas de RANGE/PROTECTED.
- **Lição reutilizável:** Não aprovar por comportamento legado quando há ambiguidade. Obter decisão prospectiva, aplicar correção mínima isolada e testes de fronteira/causalidade.
- **Evidência:** [CP22](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP22.md), [CP23](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-24_CP23.md), [CP24](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-24_CP24.md).

### LL-019

**Suporte, recorrência e métricas ausentes** — *Aplicado em candidato; gate integrado formal pendente*

- **Situação:** ProtectedTurnover/MissingProtectedRate sem suporte definido; recorrência, primeiro instante de evidência suficiente e mediana de estratos ambíguos.
- **Tratamento / resultado:** CL02: cinco barras de exposição específica PS, zero turnover válido com suporte, NA sem denominador, episódio sem promoção diagnosticado; recorrência mesma métrica em >=2 ativos ou >=2 camadas conceituais. CL03: mediana Type-7, suporte 8 células/3 ativos, mediana inferior em caso par definido, burdens e NA.
- **Lição reutilizável:** Não converter NA/INCONCLUSIVE em zero, não confundir relógio diagnóstico com deadline metodológico. Patamares/arestas e desempates definidos antes dos resultados.
- **Evidência:** [CP25](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP25.md), [CP26](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP26.md), [CP27](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP27.md), [CP28](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP28.md), [CP29](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP29.md), [CP92](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP92.md).

### LL-020

**Matcher: RecursionError em escala** — *Resolvido no escopo testado*

- **Situação:** Matcher recursivo legado falhou com 700 swings por lado.
- **Tratamento / resultado:** DP iterativo equivalente: 432 comparações idênticas em fixtures, stress de 700 swings e 700 eventos por lado PASS.
- **Lição reutilizável:** Teste adversarial de escala antes de executar grade real; remover recursão sem mudar objetivo/desempate e preservar equivalência.
- **Evidência:** [CP25](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP25.md).

### LL-021

**Matcher PS cruzava cronologia** — *Resolvido no escopo testado*

- **Situação:** Greedy de promoções PS pode produzir pares cruzados em entrada adversarial; guard apenas rejeitava sem resolver.
- **Tratamento / resultado:** CL03 aprovou DP monotônico um-a-um (max cardinalidade, min distância temporal e earliest); 108 comparações de ilha e stress de 700 promoções PASS; integração CP28 preservou digest do probe CP26.
- **Lição reutilizável:** Construir contraprova e reconhecer alcance: entrada fabricada não prova ocorrência real. Não aceitar matching não monotônico por conveniência.
- **Evidência:** [CP27](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP27.md), [CP28](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP28.md).

### LL-022

**Teste sintético não é execução formal** — *Aplicado; execução analítica formal pendente*

- **Situação:** Vários testes PASS, inclusive 114 detectores e 16 fixtures; M2 com dois FAIL e seleção por suporte INCONCLUSIVE; testes/mocks não provam mercado.
- **Tratamento / resultado:** Entradas live desativadas; gates e relatórios distintos; CP92 separa seleção do detector/estrutura. CP107 propósito SYNTHETIC_ANALYTICAL_REHEARSAL com pins próprios, sem Freeze e marcadores artificialmente pequenos.
- **Lição reutilizável:** Rotular evidência: mock, local, hospedada, conectada artificial, dados reais somente leitura ou formal. Não elevar resultado artificial ao gate seguinte.
- **Evidência:** [CP22](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP22.md), [CP24](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-24_CP24.md), [CP28](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP28.md), [CP29](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP29.md), [CP31](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP31.md), [CP53](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP53.md), [CP68](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP68.md), [CP91](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP91.md), [CP92](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP92.md), [CP104](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP104.md), [CP107](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP107.md).

<a id="infraestrutura"></a>

## Ferramentas, ambiente, infraestrutura e credenciais

### LL-023

**GitHub público não é depósito privado durável** — *Aplicado com limites*

- **Situação:** Repos públicos e artefatos Actions temporários não oferecem guarda privada permanente; 404 de artefato histórico observada.
- **Tratamento / resultado:** GitHub para código/documentos, runner e recibos não sensíveis; Neon Postgres transacional para autoridade/metadata, Object Storage para originais privados; backup independente GitHub privado. Não publicar dumps, preços ou segredos.
- **Lição reutilizável:** Verificar privacidade, retenção, recuperação e limites reais; não confundir release/artefato com WORM inviolável.
- **Evidência:** [CP06](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP06.md), [CP15](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP15.md), [CP32](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP32.md), [CP33](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP33.md), [CP49](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP49.md), [CP50](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP50.md), [CP51](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP51.md).

### LL-024

**Região e alcance do conector** — *Resolvido no escopo observado*

- **Situação:** Projetos OES em São Paulo sem Object Storage no diagnóstico; conector Neon lista/presign mas não transportava corpos; rede scratch restrita; conector GitHub não tinha Settings/Secrets/dispatch.
- **Tratamento / resultado:** Projetos CPS separados em us-east-1 (Control/DEV), Neon Free. GitHub Actions hosted para transporte real, Cloud Browser para Settings e despacho, conector para SQL/metadados e Git.
- **Lição reutilizável:** Mapear capacidades e região antes de desenhar; não testar OES, não presumir que URL presigned ou listagem valida bytes nem que conector admin permite toda API.
- **Evidência:** [CP32](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP32.md), [CP33](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP33.md), [CP34](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP34.md), [CP35](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-26_CP35.md), [CP37](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-27_CP37.md), [CP42](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP42.md).

### LL-025

**S3 403: cliente padrão e diagnóstico seguro** — *Resolvido funcionalmente; causa histórica não isolada*

- **Situação:** HOM04 GET inicial recebeu 403 genérico antes de PUT; logs sem código não isolavam assinatura, escopo ou credencial.
- **Tratamento / resultado:** AWS CLI v2, endpoint e path-style corretos, precheck autenticado, código S3 allowlisted, roundtrip e hash PASS CP42; CP43 confirmou segredo incorreto e cross-project negados. 403 não é prova de objeto inexistente.
- **Lição reutilizável:** Preferir cliente padrão, teste positivo no alvo antes do negativo, registrar códigos de erro seguros. Não atribuir causa anterior não observada; sem raw log ou segredo.
- **Evidência:** [CP38](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-27_CP38.md), [CP39](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-27_CP39.md), [CP40](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-27_CP40.md), [CP42](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP42.md), [CP43](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP43.md).

### LL-026

**Ciclo de credenciais: não revogar a cada falha** — *Política vigente*

- **Situação:** CP38/39 revogaram chaves e removeram segredos por tentativa, exigindo reprovisionamento.
- **Tratamento / resultado:** CP40 instituiu unidade de gestão por ciclo de homologação. Credenciais válidas, autorizadas, limitadas e em cofre mantidas entre falhas/pausas; encerrar ao sucesso/abandono ou expiração/comprometimento/mudança de escopo.
- **Lição reutilizável:** Não reativar revogadas; manter escopo/validade e cumprir controles externos. Não repetir emissão ou pedir aprovação para operação idêntica já autorizada.
- **Evidência:** [CP38](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-27_CP38.md), [CP39](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-27_CP39.md), [CP40](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-27_CP40.md), [CP42](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP42.md), [CP56](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP56.md), [CP61](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP61.md), [CP66](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP66.md).

### LL-027

**NOLOGIN sem senha inicial não permite reset** — *Resolvido no escopo; 7/7 custódias e autenticação via conector CP116*

- **Situação:** CP56: Neon rejeitou reset inicial; CP110 repetiu a dificuldade (diálogo sem confirmação). Habilitar LOGIN sem senha não resolveu, revertido.
- **Tratamento / resultado:** CP56 procedimento: sob administrador autorizado, criar senha inicial aleatória dentro do PostgreSQL por DO (duas gen_random_uuid(), sem retorno nem literal, NOLOGIN e validade). Depois reset final pelo Console, cofre GitHub environment restrito, conferência sem revelar valor, só habilitar LOGIN após custódia. CP111 reproduziu reset e cofre da claim; 7/7 senhas iniciais internas, 1/7 finais no cofre, tudo NOLOGIN. CP113 reproduziu com sucesso finalize e verify, 3/7 finais em custódia (Control 3/3); quatro DEV pendentes por recusa externa de criar environment, não por falha Neon (LL-053). CP116, após solução REST CP115, completou os quatro resets DEV e custódias 7/7; LOGIN seletivo após conferência, autenticação via conector 7/7. Falha de foco no formulário GitHub corrigida por clique explícito sem repetir reset; TLS direto via cofre ainda pendente.
- **Lição reutilizável:** Antes de repetir reset, localizar CP56 / TECHNICAL_INCREMENT_14. Confirmar role/branch certa, pré-condições, log seguro, validade, menor privilégio, confirmação de reset e persistência nominal. Não reexecutar DO/reset já concluídos, nem transferir senha no chat, arquivo ou log. Clipboard vazio não comprova transferência; conferir campo visível/igualdade em memória sem emitir segredo.
- **Evidência:** [CP55](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP55.md), [CP56](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP56.md), [CP61](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP61.md), [CP66](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP66.md), [CP110](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP110.md), [CP111](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP111.md), [CP116](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP116.md).

### LL-028

**SQL direto e identidade concreta** — *Resolvido no escopo conector CP116; runtime analítico direto pendente*

- **Situação:** SET LOCAL ROLE e autenticação via conector simulam/atestam partes do controle, não provam TLS direto nem cruzamento de credenciais por runner.
- **Tratamento / resultado:** CP44 psql verify-full, CA e channel_binding=require, read-only, negativos de senha e cross-project; CP56/61 identidades dedicadas, CP62 cinco logins TLS e ACL, S3 RW/RO. CP62 primeira negativa cross-S3 não classificada; segunda execução com precheck próprio e erro explícito PASS. CP116 autenticou sete logins analíticos pelo conector (ssl=false interno), 176/176 comparações de privilégios efetivos login/cap iguais, nenhum acesso cross-schema privado ou mutação direta; TLS verify-full e segredos GitHub ainda a provar no dispatch único.
- **Lição reutilizável:** Testar session_user/current_user/database, privilégios e negações concretas; nunca role admin/gestão no executor. Não aceitar timeout/404 como negação de privilégio. Respeitar identidade e escopo exatos.
- **Evidência:** [CP34](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP34.md), [CP35](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-26_CP35.md), [CP44](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP44.md), [CP55](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP55.md), [CP56](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP56.md), [CP61](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP61.md), [CP62](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP62.md), [CP105](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP105.md), [CP110](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP110.md), [CP111](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP111.md), [CP116](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP116.md).

### LL-029

**API de gestão é mais privilegiada que runtime** — *Adiado / não testado*

- **Situação:** Chave project-scoped Neon de gestão tem Editor, não leitura estrita; teste de gestão exigiria ampliar poderes sem necessidade.
- **Tratamento / resultado:** CP44/52 excluiu a chave administrativa do executor em desenvolvimento e conservou SQL/S3 de runtime mínimos. API de gestão não executada nem declarada PASS.
- **Lição reutilizável:** Não usar capacidade administrativa como solução a uma lacuna operacional nem conceder credencial ampla; justificar controles alternativos proporcionais e risco residual.
- **Evidência:** [CP44](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP44.md), [CP48](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP48.md), [CP52](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP52.md).

### LL-030

**Isolamento S3 por branch e descendentes, não prefixo** — *Resolvido para preparação; restrição de escrita analítica tratada separadamente*

- **Situação:** Credencial de branch pode abranger buckets/descendentes. Schema-only branch tentou isolar DEV real, mas role legada impediu criação; child comum não separaria credenciais.
- **Tratamento / resultado:** CP59 cancelou tentativa sem alterar legado; CP60 projeto Free exclusivo DEV real, bucket privado, Control com schema próprio e papéis distintos; CP62 testes cruzados. CP102 reconheceu storage:write inclui DeleteObject e allowlist não é IAM.
- **Lição reutilizável:** Não inferir separação por prefixo/bucket de credencial ampla. Preferir projeto/identidade distintos quando riscos justificarem; não alterar recurso de outro projeto ou elevar antiga role.
- **Evidência:** [CP43](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP43.md), [CP59](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP59.md), [CP60](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP60.md), [CP61](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP61.md), [CP62](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP62.md), [CP102](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP102.md), [CP103](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP103.md).

### LL-031

**Saídas analíticas não podem expor corpus de entrada** — *Decisão implementada parcialmente; DDL/ACL PASS; ciclo conectado pendente*

- **Situação:** Mesmo em bucket privado, S3 RW de output ampliaria acesso ao corpus pronto, incluindo DeleteObject; presign não provou impossibilidade de overwrite.
- **Tratamento / resultado:** CP103 aprovou schema privado PostgreSQL DEV para outputs insert-only transacionais por autorização/estágio e cap agregado, Control autoridade/claim/recibo, origem S3 RO. Entrega somente packet cego; verificador e writer answers distintos.
- **Lição reutilizável:** Trocar backend quando limitação material surgir em vez de confiar em allowlist de aplicativo; sem truncar resultado para caber em quota; exigir ACL real e teste antes de formal.
- **Evidência:** [CP94](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP94.md), [CP102](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP102.md), [CP103](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP103.md), [CP104](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP104.md), [CP105](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP105.md), [CP106](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP106.md), [CP107](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP107.md), [CP108](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP108.md), [CP110](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP110.md), [CP111](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP111.md).

### LL-032

**CAS, assinaturas e rollback** — *Aplicado com risco residual*

- **Situação:** Ledger transacional pode ser restaurado para estado anterior; HMAC/chaves de teste no mesmo UID não são independência; assinatura não prova monotonicidade global.
- **Tratamento / resultado:** CP35 restore isolado detectou head antigo; CP36 Ed25519 independente; CP45–48 cadeia, dois sucessores concorrentes, CAS sem force, negativo de token read-only e publicador efêmero em job distinto. CP58 integração real sintética reconciliada.
- **Lição reutilizável:** Pin independente do head; verificar assinatura, predecessor, pai único, diff e readback; preservar claim consumida mesmo após rollback. Token contents:write é repo-wide e admin pode alterar workflow; não afirmar proteção universal.
- **Evidência:** [CP30](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP30.md), [CP31](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP31.md), [CP35](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-26_CP35.md), [CP36](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-26_CP36.md), [CP45](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP45.md), [CP46](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP46.md), [CP47](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP47.md), [CP48](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP48.md), [CP52](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP52.md), [CP53](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP53.md), [CP57](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP57.md), [CP58](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP58.md).

### LL-033

**Seed e controle de concorrência** — *Resolvido no escopo*

- **Situação:** Offline gerar script de seed não significa persistência real; CP87 run #13 falhou antes do claim porque o agente omitiu seed administrativo (erro genérico).
- **Tratamento / resultado:** CP88 seed e 124 pair_scope verificados independentemente antes de único novo despacho #14; CP89 reconciliação completa. Claim único atômico, autorizações/épocas anteriores preservadas.
- **Lição reutilizável:** Pre-dispatch: conferir seed efetivamente persistido, pins, escopo, ausência de claim/outputs iniciais, autorização válida e branch; não resetar journal nem criar outro dispatch automaticamente.
- **Evidência:** [CP34](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP34.md), [CP53](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP53.md), [CP58](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP58.md), [CP77](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP77.md), [CP78](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP78.md), [CP87](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP87.md), [CP88](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP88.md), [CP89](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP89.md).

### LL-034

**Backup: snapshot/PITR não é cópia independente** — *PASS para recuperação lógica testada, não disaster recovery universal*

- **Situação:** Histórico Free limitado; restauração SQL não cobre Object Storage; reverter fonte pode reabrir grants consumidos.
- **Tratamento / resultado:** CP49 política Free + backup privado; CP50/51 recuperação lógica sintética, CP66 baseline real DEV (11.397 bytes); CP101 corpus atual 329 objetos e 13.199.220 bytes, dumps e objetos restaurados localmente sem segredos fonte na recuperação.
- **Lição reutilizável:** Backup independente privado, hashes, inventário, leitura mínima, consistência antes/depois, restore isolado e reconciliação head externo; evitar repetir cópia completa sem mudança material. Não restore em produção automaticamente.
- **Evidência:** [CP35](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-26_CP35.md), [CP49](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP49.md), [CP50](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP50.md), [CP51](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP51.md), [CP52](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP52.md), [CP66](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP66.md), [CP95](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP95.md), [CP100](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP100.md), [CP101](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP101.md).

### LL-035

**Backup TLS e ordem de catálogo** — *Resolvido no escopo*

- **Situação:** CP51 primeira execução falhou por CA bundle indisponível no cliente PG do container; recovery inicial falhou por ordem diferente das relações embora contagens/digests iguais.
- **Tratamento / resultado:** CA disponibilizado sem reduzir verify-full; comparação com ordenação canônica de registros completos de fingerprints/constraints; run final 52405116355 PASS.
- **Lição reutilizável:** Canonicalizar representação em vez de afrouxar igualdade; diagnosticar restore com dados privados, sem alterar fonte nem desativar TLS.
- **Evidência:** [CP51](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP51.md), [CP52](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP52.md).

### LL-036

**Codespace e PAT mínimo** — *Resolvido na prova de custódia; uso adiado*

- **Situação:** Workspace Restricted Mode/trust bloqueou terminal; token nativo gh secret list 403; prazo do sudo/2FA inicial expirou.
- **Tratamento / resultado:** Trust só do workspace autorizado; PAT fino temporário no repo privado com Secrets RW e Metadata RO; entrega via prompt oculto, prova fixa Ed25519 não autorizante e revogação confirmada. Codespace parado (storage persiste); CP76 dispensou dependência no fluxo atual.
- **Lição reutilizável:** Não elevar token nativo, não criar PAT amplo nem armazenar token no código. Antes de provisionar ferramentas, avaliar ganho; recursos preservados mas adiados, não reativar por padrão.
- **Evidência:** [CP72](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP72.md), [CP73](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP73.md), [CP74](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP74.md), [CP75](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP75.md), [CP76](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP76.md).

### LL-037

**Identidade do runtime e wrapper psql** — *Resolvido no escopo; risco da imagem mutável*

- **Situação:** CP68 49 testes hospedados passaram mas inventário falhou porque resolver symlink/wrapper eliminou argv[0] de psql; downstream skipped.
- **Tratamento / resultado:** Invocação via entrypoint psql preservada; versão reportada antes do check de família; segundo run 52579031282 cinco jobs PASS. Locks Python por hash, versões de ferramentas observadas; imagem hosted mutável e avisos Node checkout registrados.
- **Lição reutilizável:** Conferir dependências efetivamente usadas, wrapper e CLI no host; pin código/lock, não inferir imagem imutável nem promover mocks/placeholder. Revisar deprecation quando material.
- **Evidência:** [CP67](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP67.md), [CP68](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP68.md), [CP69](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP69.md), [CP75](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP75.md), [CP105](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP105.md), [CP106](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP106.md).

### LL-038

**Banco padrão e migrações PL/pgSQL** — *Resolvido no escopo*

- **Situação:** Conector usou neondb inexistente (3D000); CP108 migração DEV SQLSTATE 42601 por IF com CASE não parentetizado, rollback integral; Control já PASS.
- **Tratamento / resultado:** Identificar database real via catálogo. CP109 analisou gramática PL/pgSQL PostgreSQL 17, reproduziu recorte prematuro no THEN, parentetizou somente CASE em publish_impl. CP110 26 statements transação PASS e ACL DEV 100/100; Control 98/98 preservado.
- **Lição reutilizável:** Migração transacional, prova de ausência/rollback, diagnosticar offline e reaplicar só lado afetado com autorização. Checar parser/versão do servidor; teste estático não equivale a compilação real.
- **Evidência:** [CP54](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP54.md), [CP108](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP108.md), [CP109](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP109.md), [CP110](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP110.md).

### LL-039

**CA determinístico e import/setup** — *Correção offline; validação conectada pendente*

- **Situação:** Pin do CA não existia nos logs passados; psycopg/binário ausentes localmente, PYTHONPATH incorreto em primeira execução CP107/109.
- **Tratamento / resultado:** CP109 Certifi release público 2026.11.20 com bytes/SHA/licença, path relativo no bundle, verify-full preservado e 114 CAs carregadas localmente; setup de import corrigido, 139 regressões PASS. Instalação/driver e TLS efetivo novo continuam pendentes.
- **Lição reutilizável:** Não copiar CA de host arbitrário nem relaxar TLS; pin proveniência verificável/licença, confirmar em host real. Falha de import/setup não equivale a falha do método.
- **Evidência:** [CP105](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP105.md), [CP106](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP106.md), [CP107](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP107.md), [CP108](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP108.md), [CP109](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP109.md).

<a id="dados"></a>

## Aquisição, Data Feed e integridade dos dados

### LL-040

**Mercado canônico, causalidade e timestamps** — *Aplicado no escopo*

- **Situação:** Misturar venues, unidades ms/µs, calendários e prefixo antigo leva a gaps falsos e leakage; preparador legado CP30 não era reutilizável diretamente.
- **Tratamento / resultado:** Mercado canônico identificável; Data Feed contrato separado, UTC, unidade por mês e agregação de buckets completos, checksum ZIP, schema OHLCV, causalidade e prefixo até 90 dias não pontuado. HEAD-only prova disponibilidade, não conteúdo. P0 validou integridade/replay.
- **Lição reutilizável:** Não substituir exchange ou imputar para sanar lacuna de experimento congelado; distinguir timestamp fonte e tempo de confirmação, manifests e source identity.
- **Evidência:** [CP01](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP01.md), [CP05](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP05.md), [CP06](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP06.md), [CP07](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP07.md), [CP08](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP08.md), [CP09](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP09.md), [CP11](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP11.md), [CP20](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP20.md), [CP30](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP30.md), [CP31](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-25_CP31.md), [CP63](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP63.md).

### LL-041

**Manifesto excessivo por gaps duplicados** — *Resolvido no escopo*

- **Situação:** CP59 cap de manifesto estourou porque lista de gaps estava duplicada entre artefatos.
- **Tratamento / resultado:** Compactou manifesto com hashes/contagens e timestamps preservados no audit; 81 arquivos reprodutíveis em fixtures.
- **Lição reutilizável:** Manter prova completa em registros de origem, compactar referência e não apagar dados de auditoria nem mudar cap arbitrariamente.
- **Evidência:** [CP59](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP59.md).

### LL-042

**Transporte HTTP: socket fechado após Content-Length** — *Defeito reproduzido e corrigido; causa histórica CP78 não provada*

- **Situação:** CP78 executor DENIED após claim; log genérico. CP79 reproduziu OSError errno 9: HTTPResponse fecha socket após leitura exata, loop tenta settimeout novamente.
- **Tratamento / resultado:** Parar após tamanho declarado recebido ou socket fechado, verificar tamanho real, caps, framing e deadline; negativos chunked/truncado/redirect/TLS; diagnóstico enumera par/etapa sem URL, erro bruto, corpo ou segredo. CP80 chegou ao parser, não prova causa exata CP78.
- **Lição reutilizável:** Reproduzir localmente antes de retry. Logs seguros devem discriminar falhas sem vazar dados. Novo epoch/run/prefix/anchor quando claim consumida, decisão de nova tentativa.
- **Recorrência CP170 (2027-01-01):** CP168 reutilizou transporte anterior à correção CP79, CP169 falhou fechada por ContractError genérico. Em loopback TLS, reproduzido exatamente OSError errno 9 após Content-Length; causalidade histórica CP169 não provada. Reutilizado arquivo v2 idêntico do CP79 e runner bem-sucedido CP89, projetado para escopo 132 pares; 18/18 testes de transporte e 4/4 de telemetria segura PASS. Para adaptações futuras, cotejar versão corrigida proveniente da última execução bem-sucedida e incorporar regressão mínima da lição antes de habilitar novo runner, não partir de versão inicial. Não repetir homologação válida. Sem nova aquisição. [CP170](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP170.md).
- **Evidência:** [CP78](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP78.md), [CP79](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP79.md), [CP80](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP80.md).

### LL-043

**Checksum íntegro não garante qualidade semântica** — *Resolvido no escopo aprovado DEV*

- **Situação:** CP80 falhou ARCHIVE_TIMESTAMP BTCUSDT 1h dez/2020; CP81 diagnosticou um close anterior ao open em 740 linhas, checksum e ZIP íntegros.
- **Tratamento / resultado:** CP82 aprovou quarentena estrita apenas SOURCE_CLOSE_BEFORE_OPEN sob todas as invariantes de mês, ordem, unidade, OHLC etc.; raw preservado, anotação ordinal/tempos/hash, sem correção ou bridging. Produtor e verificador independentes.
- **Lição reutilizável:** Não tratar checksum como validade econômica; diagnóstico circunscrito antes de mudança prospectiva e aprovação. Inconsistência fora da classe autorizada continua fatal.
- **Evidência:** [CP80](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP80.md), [CP81](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP81.md), [CP82](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP82.md).

### LL-044

**Diagnóstico iterativo versus inventário completo** — *Resolvido no escopo DEV; QA transversal pendente*

- **Situação:** CP83 falhou em novo ARCHIVE_TIMESTAMP (BTCUSDT fev/2021); CP84 mostrou close antecipado dentro da hora (03:40:54.773 vs 03:59:59.999), não coberto por CP82.
- **Tratamento / resultado:** CP85 inventário forense autorizado dos 124 pares/248 requests revelou 90.572 linhas, 4 close-before-open, 12 early-close, 52 aberturas ausentes. CP86 aprovou SOURCE_EARLY_CLOSE estrito e registro hash-bound dos 124 ZIPs/checksums; manter demais erros fatais; drift bloqueia antes do parsing.
- **Lição reutilizável:** Depois de falhas da mesma família, inventariar universo DEV autorizado sem publicar dataset, sem tocar fases futuras e sem aceitar linhas inválidas; decidir política única e prospectiva com evidência.
- **Atualização CP171 (2027-01-02):** transporte corrigido retornou 194 corpos, 96 pares verificados, par 97 SOLUSDT 2021-12 rejeitado por PAIR_CONTRACT (invariante/validade do checksum não demonstrados). Workflow acoplado descartou os corpos ao falhar e não reutilizou a estratégia de inventário CP85. Preferir captura raw-first privada e limitada, com hash e custódia durável antes de validação local completa, preservando evidência parcial em falha de transporte sem aceitar dados. Não repetir aquisição por anomalia; não alterar parser sem evidência. Candidato 4/4 offline, sem nova aquisição. [CP171](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-02_CP171.md).
- **Atualização CP172 (2027-01-02):** captura raw-first 132/132, readback SHA e cópia durável privada antes da validação. Todos os checksums/ZIP PASS; 131/132 parser aceitos, par 97 SOLUSDT 2021-12 com uma linha close tardio +476 ms. 132 aberturas ausentes e 32 early-close em corpus; novo caso não admitido. Inventário completo local evita nova aquisição e permite decisão única de quarentena estrita pinada, sem correção de preço ou metodologia. [CP172](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-02_CP172.md).
- **Evidência:** [CP83](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP83.md), [CP84](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP84.md), [CP85](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP85.md), [CP86](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP86.md).

### LL-045

**Lacunas sincronizadas e ilhas** — *Resolvido para admissão do corpus; análise formal pendente*

- **Situação:** 68 incidências ativo-hora sem candle utilizável (52 ausências +16 quarentenas), 17 horários comuns aos quatro ativos; lacuna invalida warmup e ligação estrutural.
- **Tratamento / resultado:** CP89 preparação independente 124 pares, 329 objetos, 81 artefatos, 90.556 válidas; CP90 aprovou 32 células com buckets completos apenas (2.896/2.916 1d;17.472/17.496 4h), reinicializar contexto/estado por ilha, denominador real e NA/INCONCLUSIVE/HOLD. CP99 confirmou 96 ilhas.
- **Lição reutilizável:** Manter raw/audit e quarentena; não bridge/interpole ou trocar fonte, nem inferir suficiência de métrica por cobertura geral. Política específica ao experimento; generalização depende de decisão.
- **Atualização CP173 (2027-01-02):** 122/122 artefatos recomputados, 48 células verificadas, 96.027/96.192 slots únicos, 24/24 densidade agregada por TF mas só 3/24 maior ilha scored >= mínimo agregado (descritivo, não novo gate). 93 incidências scored em 8 horários distintos comuns entre ativos, dependência positiva substancial. Nominalizar mais células não prova independência nem suporte; reaplicar CP90 prospectivamente mediante adjudicação. [CP173](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-02_CP173.md).
- **Evidência:** [CP11](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP11.md), [CP86](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP86.md), [CP89](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP89.md), [CP90](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP90.md), [CP91](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP91.md), [CP99](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP99.md).

### LL-046

**QA transversal do Data Feed** — *Aberto / adiado*

- **Situação:** Anomalias reais repetidas foram descobertas durante preparação Asset; função de auditoria não deve ficar duplicada e restrita ao módulo consumidor.
- **Tratamento / resultado:** DF-QA-001 registrado no roadmap crypto-pro-datafeed PR #2, aberto/adiado. Preparador e verificador de Asset mantêm controles aprovados atuais.
- **Lição reutilizável:** Na futura revisão do Data Feed, incorporar qualidade histórica desde aquisição, contratos e proveniência por tipo de anomalia e fonte; não reabrir agora o experimento nem tratar backlog como implementado.
- **Evidência:** [CP82](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP82.md), [CP85](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP85.md), [CP86](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP86.md), [CP89](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP89.md), [CP90](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP90.md), [CP95](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP95.md), [CP111](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP111.md).

<a id="execucao"></a>

## GitHub Actions, evidência e recuperação operacional

### LL-047

**workflow_dispatch e ambiente protegido** — *Resolvido no escopo*

- **Situação:** Workflow manual precisa ser registrado na default branch; branch dedicada diferente da permitida pelo environment fez CP96 falhar antes do runner, sem GET.
- **Tratamento / resultado:** Registro inerte na main quando necessário, job sempre skipped lá e execução restrita à branch exata. CP97 reaproveitou branch homologada, adicionou apenas driver/workflow; nenhuma flexibilização de proteção. CP99 retirou registro temporário após terminal.
- **Lição reutilizável:** Conferir owner/actor, ref/head, environment rule, path, attempt 1, scope e permissões antes de despacho. workflow_dispatch permite iniciar manualmente, não significa IN_PROGRESS. Não trocar proteção para contornar erro.
- **Evidência:** [CP15](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP15.md), [CP16](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP16.md), [CP37](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-27_CP37.md), [CP58](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP58.md), [CP62](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP62.md), [CP95](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP95.md), [CP96](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP96.md), [CP97](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP97.md), [CP99](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP99.md).

### LL-048

**Fila prolongada e diagnóstico de franquia** — *Resolvido no caso; causa da fila não estabelecida*

- **Situação:** CP97 run #2 permaneceu QUEUED cerca de 2h23; Free tinha headroom e runner padrão; incidente Actions observado, causalidade não demonstrada.
- **Tratamento / resultado:** CP98 cancelamento autorizado confirmado terminal cancelled, steps=null; novo único despacho com head distinto (marcador sem mudança funcional) e autorização renovada. #3 CP99 SUCCESS após espera. Sem alteração funcional/plano/segredos.
- **Lição reutilizável:** Verificar disponibilidade runner, dependências/needs, concorrência/proteção, franquia/status e evidência de início. Não presumir Free como causa, não cancelar/rerun repetidamente, reconciliar antes de novo despacho e preservar contrato de tentativa única.
- **Evidência:** [CP96](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP96.md), [CP97](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP97.md), [CP98](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP98.md), [CP99](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP99.md).

### LL-049

**Interrupções de uso e preservação de trabalho** — *Aplicado*

- **Situação:** Conversas e operações foram suspensas por limite de uso; risco de duplicar dispatch, rotacionar credencial ou perder estado (CP48/66/78/88/98).
- **Tratamento / resultado:** Checkpoint imutável, refs e leitura do run existente, reconciliar terminal e artefatos; CP66 retomou formulário preservado sem segunda alteração; CP88/89 somente acompanhamento #14. CP98 distinguia refs verificadas de expectativas.
- **Lição reutilizável:** Ao retomar, primeiro checar efeitos externos (run, commit, cofre, SQL, S3). Não assumir tentativa não executada; não repetir autorização consumida nem descartar evidência válida.
- **Evidência:** [CP01](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP01.md), [CP02](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP02.md), [CP03](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP03.md), [CP48](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-28_CP48.md), [CP66](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP66.md), [CP78](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP78.md), [CP88](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP88.md), [CP89](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP89.md), [CP98](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP98.md), [CP99](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP99.md).

### LL-050

**Pré-flight de bytes e escopo de PASS** — *PASS no escopo limitado*

- **Situação:** HEAD-only, integridade por metadados, backup e resultado analítico são níveis diferentes; preflight não autoriza detector ou nova aquisição.
- **Tratamento / resultado:** CP95–99 read-only somente 65 GET limitados (manifesto +64 blobs), 3.175.433 bytes, 32 células, 64 hashes, 96 ilhas, sem replay ou preço no log. CP101 recuperação lógica integral separada.
- **Lição reutilizável:** Marcar BYTES_VERIFIED_NO_ANALYSIS; testar gates/identidade antes do segredo, não repetir preflight/backup/#14 sem divergência material. Evidência mínima, não declarar DEV formal.
- **Evidência:** [CP20](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP20.md), [CP90](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP90.md), [CP91](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP91.md), [CP94](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP94.md), [CP95](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP95.md), [CP96](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP96.md), [CP97](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP97.md), [CP98](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP98.md), [CP99](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP99.md), [CP100](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP100.md), [CP101](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP101.md).

### LL-051

**Publicação, entrega e respostas de revisão** — *Em validação conectada / HOLD operacional CP111*

- **Situação:** Pacote de saída privado e respostas devem ser imutáveis, vinculados à autorização e visíveis apenas ao papel certo; risco de duplicata, adulteração e exposição de identidade.
- **Tratamento / resultado:** CP103–107 insert-only, único por estágio, RESULT independente antes de terminal, signer sem market body, CAS receipt, entrega packet-only e ANSWERS one-shot. 139 regressões até CP109; DDL Control/DEV 98/98 e 100/100 CP110; sete identidades NOLOGIN CP111.
- **Lição reutilizável:** Verificar concretamente session_user, ACL e contraprovas de cap, escopo e duplicata; distinguir novo ciclo artificial de formal; não ativar formal até Freeze e autorização específica.
- **Evidência:** [CP93](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP93.md), [CP94](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP94.md), [CP103](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP103.md), [CP104](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP104.md), [CP105](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP105.md), [CP106](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP106.md), [CP107](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP107.md), [CP108](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP108.md), [CP109](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP109.md), [CP110](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP110.md), [CP111](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP111.md).


### LL-052

**PUT condicional, range limitado e recibo não autorizante** — *PASS em preflight conectado artificial*

- **Situação:** adaptadores CP64 mostravam PUT condicional/RO range e callbacks apenas em mock; isso não comprovava compatibilidade do serviço S3 real, imutabilidade da escrita prevista nem publicação da âncora.
- **Tratamento / resultado:** CP65 run 52519052622: conditional PUT inicial, duplicate PUT 412 PreconditionFailed com original preservado, range parcial/completo sob cap e hash independente, oito tabelas SQL vazias, recibo artificial assinado, publicador efêmero e CAS non-force auditado. CP65 não autorizou aquisição ou grant real.
- **Lição reutilizável:** testar os contratos do provedor que importam ao runtime com marcador artificial e negativa concreta; range precisa ContentRange e tamanho exatos. Não confundir guarda condicional por operação com garantia IAM de impossibilidade de DeleteObject/overwrite pela mesma identidade (consultar as lições sobre Isolamento S3 e Saídas analíticas).
- **Evidência:** [CP57](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP57.md), [CP62](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP62.md), [CP64](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP64.md), [CP65](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-29_CP65.md), [CP102](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP102.md), [CP103](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP103.md).

### LL-053

**GitHub recusa a criação de novo environment** — *Resolvido no escopo; causa UI não determinada*

- **Situação:** CP113, depois de dois environments Control novos criados e protegidos, a UI GitHub retornou "There was an error saving your new environment." para o primeiro environment DEV, sem diagnóstico específico.
- **Tratamento / resultado:** Reconciliada a lista, ausência confirmada; uma tentativa controlada adicional com o nome exato foi recusada. Inventário final confirmou ausência dos quatro DEV e signer, três Control preservados. Nenhuma credencial DEV foi resetada e nenhum login/dispatch ativado. GitHub Status indicava incidente recente de fila de runners resolvido, sem nexo causal demonstrado com a operação de environments.
- **Lição reutilizável:** Configurar e confirmar destino restrito antes de reset/transferência; reconciliar efeitos externos após erro genérico antes de qualquer repetição, preservar segredos já custodiados, distinguir falha UI de limite de plano ou incidente e investigar rota autorizada alternativa antes de nova tentativa. Não ampliar proteção ou compartilhar cofre para contornar falha. Este é tratamento seguro do impasse, ainda não solução comprovada.
- **Recorrência CP114:** sessão atualizada, tentativa com o outro environment necessário DEV Verify também recusada; ausência reconciliada, sem novo reset. Repositório público confirmado, documentação oficial suporta environments no Free e não documenta teto de 12. Causa aberta. Rota REST oficial exige Administration write; avaliar autorização específica, token temporário de único repo e revogação após uso, sem compartilhamento de cofres. Não pressupor que o incidente de filas foi causa.
- **Resolução CP115:** proprietário autorizou PAT fino e Codespace temporário existente sob franquia US$0 bloqueada; Administração write + Metadata read, único repo, validade mínima. Busca filtrada corrigiu seleção errada antes de emitir. API oficial PUT environments e POST branch policy com GET readback criou os cinco destinos exatos; 8/8 regras reconciliadas com GET público independente. O erro UI não foi causalmente identificado. PAT revogado após interrupção e nova verificação Mobile; Codespace inativo. Usar rota REST autorizada e evitar reemissão/novos recursos quando já concluído. [CP115](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP115.md). [CP114](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP114.md), [docs de environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments), [API](https://docs.github.com/en/rest/deployments/environments), [limites](https://docs.github.com/en/actions/reference/limits).
- **Evidência:** [CP113](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP113.md), [workflow candidato CP109](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/blob/3ff5ee7ac3a88829b2527ffe04bf02a5a762ddc0/03-componentes/24-asset/experimental/P1/D1-002/ANALYTICAL_TECHNICAL_WORKFLOW_CANDIDATE.yml), [GitHub Status](https://www.githubstatus.com/history).

### LL-054

**Precheck hospedado PASS, primeira role stage FAIL com diagnóstico genérico** — *Resolvido no escopo técnico; causa original #1 indeterminada*

- **Situação:** CP118/119, run único 53053216643. Admission e precheck de claim passaram, Execute single role stage falhou com exit 1 e mensagem genérica ARTIFICIAL TECHNICAL STAGE FAILED; 12 jobs skipped. Não houve claim persistida, package ou recibo.
- **Tratamento / resultado:** Conciliação administrativa dos dois projetos e âncora; autorização expirada e scope desativado sem excluir registros; temporária main retirada. Preservados segredos CP40. Causa indeterminada porque wrapper suprime exceção; não repetir despacho nem resetar credenciais por hipótese.
- **Lição reutilizável:** Planejar observabilidade segura antes de ensaio one-shot. Informar estágio/subetapa, classe de falha em allowlist (incluindo SQLSTATE permitido), sem exception message, traceback, DSN, segredos ou payload. Diferenciar admission repetida, needs, driver, shape/identidade secret, CA/TLS, sessão SQL, negativa esperada, execução/commit; testar offline redação e contraprovas antes de novo ciclo. Conector direto interno não garante TLS externo. Não confundir PASS do precheck com PASS do role stage.
- **Evidência:** [CP118](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP118.md), [CP119](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP119.md), [run #1](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/actions/runs/53053216643).

- **Atualização CP120 (2026-12-31):** releitura do log confirmou instalação das versões e pip check, mas não o vínculo do segredo nem autenticação. Candidato offline implementa códigos fixos de operação/fase/SQLSTATE, sem conteúdo sensível; testes 141/141 Asset, 15/15 Data Feed e medição do bundle 111/111 (driver real ausente localmente). Causa do ensaio anterior ainda indeterminada; nenhum novo despacho. [CP120](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP120.md), [incremento 77](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/blob/8b2387f31a4a5ca0859c30762246135709437477/03-componentes/24-asset/experimental/P1/D1-002/TECHNICAL_INCREMENT_77.md).

- **Atualização CP122 (2026-12-31):** run #2 53060908626 diagnosticou WRONG_SCOPE_NEGATIVE / SQL_TLS_EVIDENCE / NONE / UNEXPECTED_REJECTION. Conexão verify-full completou, sessão login/login/database correta, mas evidência SQL coalescida false bloqueou antes do CLAIM. [Neon documenta a terminação TLS no proxy](https://neon.com/docs/connect/connect-securely#check-that-a-connection-is-encrypted); pg_stat_ssl mede o hop do compute, não o cliente. Verificar TLS no próprio cliente libpq por PGconn.ssl_in_use, disponível no tag psycopg 3.3.11, mantendo CA/hostname verify-full e identidade SQL. Não enfraquecer o controle nem resetar senha por hipótese. Novo escopo fechado, zero state/package/recibo, sem retry; causa #1 ainda indeterminada. Correção offline pendente. [CP122](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP122.md), [run #2](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/actions/runs/53060908626).

- **Atualização CP123 (2026-12-31):** correção implementada: verificar PGconn.ssl_in_use is True antes de qualquer SQL, negar false/ausente/tipo incompatível/exceção sem fallback, rollback/close; identidade SQL independente, verify-full/CA/hostname preservados. 17/17 dirigidos, 142/142 Asset, 15/15 Data Feed, bundle 111/111; driver ausente localmente, contraprovas via mocks. Candidato offline PASS, ensaio conectado ainda HOLD, não reabrir escopos ou resetar segredos. [CP123](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP123.md), [incremento 80](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/blob/772531c3721fac082384fbcc7f55910205e4bb6e/03-componentes/24-asset/experimental/P1/D1-002/TECHNICAL_INCREMENT_80.md).

- **Atualização CP125 (2026-12-31):** run #3 53067240205 PASS 14/14, 28/28 marcadores, TLS cliente verify-full e negativos SQL obrigatórios passaram no driver real 3.3.11. Control COMPLETE, RESULT/REVIEW/ANSWERS 4493 bytes, cadeia de hashes e recibo Ed25519 reconciliados; scope expirado/inativo, temporária retirada, segredos CP40 preservados. Correção CP123 confirmada; não resetar credenciais nem repetir o ensaio sem evidência material. Causa original #1 continua indeterminada; não atribuir retrospectivamente o erro ao TLS. [CP125](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP125.md), [run #3](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/actions/runs/53067240205).

### LL-055

**GitHub environment único por job: custódia S3 RO sem ampliar escopo** — *Resolvido na preparação; autenticação formal pendente*

- **Situação:** o runner formal precisa de leitura do corpus já preparado e gravação de saída PostgreSQL no mesmo job, mas a credencial S3 RO anterior estava em environment protegido por outra branch (CP128). Segredo GitHub é write-only, Neon exibe valor só na emissão; não resetar credenciais anteriores ou ampliar regras para contornar isso.
- **Tratamento / resultado:** CP129 reutilizou os oito environments e a branch já autorizada, instalou workflow novo inativo; emitiu exclusivamente nova credencial storage:read com validade limitada de 30 dias, única branch/bucket privado DEV, custódia direta UI Neon→campo de segredo do ambiente output-publish (quatro campos, readback apenas nominal, escopo verificado pelo conector), sem exposição no repositório/chat, sem reset/RW/novo PAT ou intervenção humana. A autenticação da nova chave não foi testada; aguardar execução autorizada. A credencial Neon é branch-wide/descendentes, não prefixo; o código deve limitar os GETs à lista de hashes/chaves admitida.
- **Lição reutilizável:** distinguir restrição de custódia de necessidade de novo ambiente: verificar capacidade efetiva do conector e recuperar apenas valor seguramente disponível; se irrecuperável, emitir credencial de privilégio mínimo e expiração, apenas com autorização. Não usar workflow para revelar segredo ou duplicá-lo indiscriminadamente. Guard default deny e ausência de registro/ativação preservam separação preparação/execução; confirmar destino e escopo, não exigir ensaio conectado redundante só para readback nominal.
- **Evidência:** [CP129](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP129.md), [runner inativo](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/commit/48f0da14fd9f84856b07ab60f94bd3800158c407); LL-026/030/047 correlatas.

### LL-056

**Sucesso técnico não implica aprovação metodológica** — *aplicado com limites*

- **Situação:** primeira execução formal DEV D1-002 concluiu 12/12 etapas do workflow, mas seleção global INCONCLUSIVE e zero candidatos globais elegíveis. O sucesso de etapas de revisão e entrega pode significar verificação da ausência de elegibilidade, não criação de pacote ou revisão humana aprovada.
- **Tratamento / resultado:** conferir estado terminal, recibo/âncora, identidades e pacote privado; consultar somente status e contagens necessários pelo papel verificador; preservar RESULT, não produzir REVIEW/ANSWERS artificiais, fechar Control/DEV e retirar ativação temporária. Separar o diagnóstico metodológico dos cinco bloqueios do diagnóstico de infraestrutura; causa específica ainda não demonstrada.
- **Lição reutilizável:** estabelecer significado dos estados técnicos e metodológicos antes de promover candidatos; não repetir ensaio técnico, relaxar critérios, retunar ou acessar VAL/HOLDOUT para contornar inconclusão. Usar evidências preservadas para investigação dirigida, sem abrir novo gate ou forçar revisão humana inelegível; confirmar o fechamento operacional e autorização de qualquer novo acesso.
- **Evidência:** [CP133](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP133.md), [run #1](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/actions/runs/53088067380).

- **Recorrência/atualização (2027-01-01):** [CP135](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP135.md): diagnóstico dirigido READ ONLY do RESULT identificou mecanismos distintos de inconclusão: suporte amostral de métrica, indeterminação estrutural, aplicabilidade de comparações e limite de capacidade Pareto. Distinguir causa imediata do bloqueio de causa subjacente; não transformar observações DEV em ajustes retrospectivos ou promover proposta parcial como lock global. Preservar evidência original e deliberar prospectivamente; sem novo gate ou execução.

- **Atualização (2027-01-01):** [CP136](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP136.md): localização complementar por ativo, janela e configuração em RESULT privado, sem reexecutar. Mapear concentração e distinguir falta de suporte, NA, indeterminação e capacidade global antes de propor revisão; não inferir causalidade a partir de associação e não divulgar evidência privada.

- **Atualização (2027-01-01):** [CP137](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP137.md): cotejo com DF-01/CL01–03 e especificações reaproveitadas. Preservar a abstinência legítima, distinguir adequação funcional de mensurabilidade e tratar capacidade Pareto como decisão explícita de escopo; investigar proporcionalidade sem flexibilização retrospectiva. Prova sintética e eventual diagnóstico causal são propostas, não novos gates ou autorização de acesso.

- **Atualização (2027-01-01):** [CP138](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP138.md): [ensaios sintéticos reproduzíveis](ASSET_PRO_DIAGNOSTICO_SINTETICO_CP138.md), 19/19 casos e 28/28 regressões PASS; distinguir abstinência funcional, mensurabilidade e suporte; composição global diferencia grupo inconclusivo de ausência conclusiva de candidato. Não converter observação artificial em causalidade real ou lock.

- **Atualização (2027-01-01):** [CP139](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP139.md): diagnóstico causal limitado de cinco células DEV reais, com 8/8 replays estruturais coincidentes, verificações M3 e de suporte PS. Investigar separadamente exposição em ilhas, oportunidade, seletividade, aplicabilidade e suporte; correspondência observada perfeita pode ser inconclusiva quando o suporte é insuficiente, e suporte válido não equivale a qualidade. Não extrapolar amostra dirigida, preencher gaps, alterar limiares retrospectivamente ou confundir diagnóstico com nova seleção. Evidência granular privada preservada; eventual revisão prospectiva proporcional requer decisão própria.

- **Atualização (2027-01-01):** [CP140](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP140.md): [proposta prospectiva](ASSET_PRO_PROPOSTA_REVISAO_AVALIACAO_CP140.md), ainda não aprovada, de separar exposição contínua, oportunidade (evitar circularidade), suporte e mérito; manter requisitos vigentes como baseline, planejar amostra independente sem seleção por resultados, usar stop rule de simplificar/adiar se inviável. Não confundir elaboração documental autorizada com mudança metodológica ou nova execução.

- **Atualização (2027-01-01):** [CP141](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP141.md): [ficha de viabilidade](ASSET_PRO_FICHA_VIABILIDADE_AVALIACAO_CP141.md); calendário candidato não pontuado não equivale a amostra independente elegível, e quantidade prevista exatamente no mínimo de agregação implica ausência de margem para perda de células. Antes de investir nova execução, verificar metadata de disponibilidade/exposição, distinguir HEAD de integridade e suporte, considerar stop rule de adiamento; sem mudar critérios ou abrir reserva.

- **Atualização (2027-01-01):** [CP142](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP142.md): qualificação HEAD-only 64/64 HTTP 200, 32/32 pares, [manifesto de metadados](ASSET_PRO_CP141_ELIGIBILITY_METADATA.json) conciliado por SHA-256. Disponibilidade não comprova integridade, inexistência de exposição, oportunidade ou suporte. A matriz candidata tem exatamente o mínimo de células válidas obrigatório, risco material que permanece mesmo com disponibilidade integral; preferir adiamento/simplificação explícita a consumir rodada sem justificativa suficiente. Reusar workflow e prova existente, sem novos ambientes, sem aquisição ou execução analítica.

- **Atualização (2027-01-01):** [CP143](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP143.md): adiamento aprovado, [avaliação de continuidade modular](ASSET_PRO_PLANO_CONTINUIDADE_SEM_HOMOLOGACAO_D1_CP143.md). Separar unidade independente, preparação com referência artificial e homologação integrada dependente; falha/inconclusão de um piloto não exige paralisar trabalho ortogonal, mas tampouco autoriza promover saídas dependentes. Preservar ordem formal, contratos, resultado original e stop rule; recomendar pacote único de menor retrabalho, sem novos microgates.

- **Atualização (2027-01-01):** [CP144](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP144.md): [especificação candidata D3](../../03-componentes/24-asset/D3_TEMPORAL_PARTICIPATION_WORKING_SPEC.md), independente do detector D1, com baseline causal anterior, separação unidade/zero/ausente e 20 casos sintéticos previstos. Distinguir contrato de comportamento candidato de limiar empírico e homologação; ainda sem execução ou alteração normativa.

- **Atualização (2027-01-01):** [CP145](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP145.md): [review D3 isolado](../../03-componentes/24-asset/experimental/D3/D3_TEMPORAL_PARTICIPATION_OFFLINE_REVIEW.md), 20/20 sintéticos PASS. Distinguir erro de infraestrutura/fixture (dois testes inicialmente não chegaram ao algoritmo por colisão de nome do parâmetro com campo alternativo) de falha do algoritmo; corrigir helper sem mudar expectativas e repetir os casos. Reutilizar P0 replay e preservar fronteira de homologação empírica, não criar novos ambientes ou gates.

- **Atualização (2027-01-01):** [CP146](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP146.md): encerramento técnico-sintético D3 aprovado sem homologação empírica. [Especificação candidata D5](../../03-componentes/24-asset/D5_PRICE_DYNAMICS_WORKING_SPEC.md) diferencia magnitude, velocidade média e eficiência, congela referência de volatilidade candidata antes dos movimentos avaliados para evitar auto-normalização, não usa janelas artificiais como pernas estruturais nem converte ausência de denominador em neutralidade. Reuso conceitual TR e controles P0 sem importar parâmetros D1. Nenhuma execução ou calibração; seguir unidade isolada apenas após aprovação.

- **Atualização (2027-01-01):** [CP147](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP147.md): [review D5 isolado](../../03-componentes/24-asset/experimental/D5/D5_PRICE_DYNAMICS_OFFLINE_REVIEW.md), 20/20 PASS. Preservar a distinção entre referência de volatilidade pré-movimento e TR contemporâneo, sinal exato e display arredondado, zero baseline/path e ausência de histórico. A validação de restart combina hash/posição confiáveis com P0 original e estado de lane; não confundir equivalência sintética com integração empírica. Não reexecutar D3 nem D1 sem necessidade material, não criar ambientes/gates.

- **Atualização (2027-01-01):** [CP148](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP148.md): encerramento sintético D5 aprovado, sem homologação. [D2 contrato condicional](../../03-componentes/24-asset/D2_STRUCTURAL_LOCATION_WORKING_SPEC.md): referência exógena válida como fixture não demonstra origem estrutural D1; distinguir geometria conhecida de cobertura completa, ausência de referência de espaço livre, composite display de leaf contrário material, delta de preço de mudança de mapa. Preservar origens, roles, as-of e initial/current; não converter overlay em confluência/score ou conclusão de mercado. Sem código/execução e sem novo gate.

- **Atualização (2027-01-01):** [CP149](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP149.md): [review D2 isolado](../../03-componentes/24-asset/experimental/D2/D2_STRUCTURAL_LOCATION_OFFLINE_REVIEW.md), 20/20 PASS. Distinguir geometria, papel/materialidade e cobertura declarada; zero ao tocar leaf não equivale a ausência de referência. Preservar o snapshot inicial mesmo se o cenário faltar temporariamente; não preencher retroativamente, exigir revisão nova quando o mapa muda e invalidar comparação após gap ou alteração de conjunto ativo. Prova artificial não resolve seleção D1, cobertura real ou P2 formal. Sem novos ambientes/gates.

- **Atualização (2027-01-01):** [CP150](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP150.md): encerramento técnico-sintético D2 aprovado; [D4-Core contrato condicional](../../03-componentes/24-asset/D4_CORE_LIQUIDITY_WORKING_SPEC.md) proposto, sem execução. OHLC observado não é observed liquidity; distinguir SLPZ proxy e geometria derivada, toque e ultrapassagem estrita, retorno à borda e reclaim integral, abertura/prior close além da referência e sweep candidato. Fixar referência antecedente no open, não atribuir ordem intrabar, manipulação, direção, fluxos ou stops a geometria. Displacement de corpo e de closes não equivale a order imbalance. Preservar Advanced opcional e suficiência por classe; nova implementação requer aprovação.

- **Atualização (2027-01-01):** [CP151](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP151.md): [review D4-Core isolado](../../03-componentes/24-asset/experimental/D4/D4_CORE_LIQUIDITY_OFFLINE_REVIEW.md), 20/20 PASS offline. Referência congelada no open; revisão/retirada posterior visível não reclassifica retroativamente a excursão; metadado tardio separado e future IDs ausentes. Distinguir candle que começa além da zona, salto contíguo, gap real e sweep candidato; bilateral preserva ordem intrabar desconhecida. Não confundir preço observado com liquidez observada ou geometria com intenção, e não promover prova artificial a P5. P0 original reaproveitado, sem novos ambientes ou gates.

- **Atualização (2027-01-01):** [CP152](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP152.md): encerramento técnico-sintético D4-Core aprovado; [contrato transversal O1–O6](../../03-componentes/24-asset/ASSET_OUTPUT_CSE_CONTRACT_WORKING_SPEC.md) proposto. Status de validação, suficiência, disponibilidade local e estado de mercado são eixos distintos. Null não é zero, ausência não é No Setup/Neutral, suspensão preserva último lifecycle sem novo evento, CSE não recalcula D1–D5. Mesma fonte lógica para relatório e saída estruturada, evidências/limitações mantidas; não acrescentar gate nem promover fixture. Nomenclatura CSE preservada conforme README canônico (Crypto Strategy Engine); contrato Asset-side não aprovação downstream. 12 casos artificiais propostos não executados.

- **Atualização (2027-01-01):** [CP153](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP153.md): [review de representação isolada](../../03-componentes/24-asset/experimental/OUTPUT/ASSET_OUTPUT_CSE_OFFLINE_REVIEW.md), 12/12 PASS offline. Uma fonte lógica imutável gera projeção textual e estruturada sem recalcular ou alterar semântica. Verificar inconsistência de alegação global SUFFICIENT contra campos já fornecidos, sem criar avaliador; durante suspensão preservar último estado/evidência/história, não transformar perda de dados em invalidação ou No Setup. Projeção JSON legível e schema genérico artificial não equivalem a report final/integração CSE ou validação semântica plena. P0 canonical JSON/hash reutilizados, sem novo gate ou plataforma.

- **Atualização (2027-01-01):** [CP154](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP154.md): encerramento técnico-sintético Output/CSE aprovado; [contrato candidato de síntese](../../03-componentes/24-asset/SYNTHESIS_EVIDENCE_WORKING_SPEC.md), sem execução. Papéis de evidência são relativos à hipótese, linhagem compartilhada não é voto independente, conflito crítico/epistêmico afeta dependência identificada sem invalidar automaticamente mercado. Distinguir gate negativo verificado e indeterminado, preservar conflitos e concorrentes, não compensar por soft evidence/CSM/Confidence, e não transformar todos os gates artificiais satisfeitos em Confirmed. P6 formal e classificação real pendentes; 16 casos propostos.

- **Atualização (2027-01-01):** [CP155](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP155.md): [review síntese condicional](../../03-componentes/24-asset/experimental/SYNTHESIS/SYNTHESIS_EVIDENCE_OFFLINE_REVIEW.md), 16/16 PASS offline. Evidência derivada não torna fonte indisponível verificável; lineage compartilhado preservado sem voto. Conflito crítico/epistêmico local, negativo independente verificado distinto de indeterminado, D3 obrigatório F2/F4 não substituído, all-supplied gates não Confirmed. Resolução explícita sustentada em nova fixture, não inferida pelo preço; classificação fornecida vs admitida. Sem P6 formal, motor analítico, CSE runtime, novo gate ou homologação.

- **Recorrência/atualização (2027-01-02):** [CP178](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-02_CP178.md): execução expandida experimental local única COMPLETE, readback e evidência privada reconciliados, seleção global INCONCLUSIVE. Aumento de 16 para 24 células/TF com mesmos dias-ativo esperados, calendário e composição distintos, não resolveu o resultado global. Suporte, indeterminação, aplicabilidade e capacidade Pareto continuam mecanismos distintos; não inferir causa da contagem de células nem promover proposta regional. Recomendado stop rule A para expansão adicional e revisão prospectiva com evidência existente, sem retuning ou gates novos.

## Pontos ainda abertos, adiados ou de alcance limitado na base CP111

| Assunto | Disposição / referência |
|---|---|
| D1-002 — validação técnica artificial conectada | CP125 PASS 14/14 no terceiro run, reconciliação e fechamento completos. Causas #1 indeterminada, #2 evidência server-side corrigida CP123 e comprovada CP125. Não repetir sem evidência material; preparar Execution Freeze para aprovação própria. |
| D1-002 — Execution Freeze, execução formal DEV, VAL, HOLDOUT | Freeze CP130, formal DEV CP133 concluído tecnicamente, seleção INCONCLUSIVE; diagnóstico dirigido concluído CP135; avaliação prospectiva pendente, VAL/HOLDOUT e lock não autorizados. |
| DF-QA-001 | Aberto/adiado no [Data Feed](https://github.com/rogerio-raposo/crypto-pro-datafeed/pull/2); qualidade histórica transversal deve ser revisitada no roadmap. |
| Autoridade de governança independente | Adiada CP76, recursos preservados; reavaliar se houver necessidade material ou risco pré-comercial. |
| Risco admin/maintainer, publisher repo-wide, desastre de conta | Aceitação limitada ao desenvolvimento CP52/76; não proteção WORM nem independência criptográfica humana. |
| Driver/CA/lock hospedado para novo backend analítico | CP125 PASS no escopo artificial, DDL/ACL real aprovados; identidade formal/Execution Freeze pendentes. |
| Causas não demonstradas | Primeiro 403 S3 CP39, primeira negativa cross-S3 CP62, CP78 erro original e fila CP97/98; não transformá-las em causas comprovadas, ainda que tratamentos tenham funcionado. |
| Revisão humana e blinding | Single reviewer e inferibilidade em certos casos documentadas; melhoria de cegamento JSON CP103 não garante anonimato inferencial. |
| Recuperação completa | CP101 comprova recuperação lógica isolada do corpus atual; não comprova desastre de toda organização/conta ou restauração Neon de produção. |

## Procedimento de manutenção (leve e incremental)

- **Uma única fonte viva:** este arquivo no Volume IV; acrescentar registros correlatos em vez de criar documentos concorrentes. Outros módulos podem criar catálogo próprio quando necessário e referenciar estas lições. Os links dos checkpoints permanecem imutáveis; a mudança do registro vivo é rastreada pelo Git.
- **Gatilhos:** nova ocorrência relevante, recorrência de ocorrência já catalogada, decisão de arquitetura/ferramenta, nova evidência que confirma/refuta hipótese, resolução ou mudança material dos limites. Registrar junto ao checkpoint ou entrega em que se documenta o ocorrido; pequenas correções operacionais cabem na lição existente. Não criar aprovação ou checkpoint isolado para cada frase.
- **Identidade:** usar próximo LL sequencial, nunca renumerar ou reciclar IDs; para recorrência atualizar a mesma lição com data, evidência e mudanças, mantendo a história no Git. Classificar estado sem confundir tratamento funcional com causa comprovada.
- **Estados recomendados:** aplicado/decisão; resolvido no escopo; aplicado com limites; em validação; aberto; adiado; superado (indicar sucessor). Se for hipótese ou proposta, sinalizar expressamente.
- **Prioridade:** se surgir conflito, prevalece a política ou especificação vigente de maior autoridade; sinalizar divergências. Para outros projetos, revalidar stack, versão, limites, contexto e risco; não transferir autorização, credencial ou regra experimental automaticamente.
- **Revisão:** verificar cobertura e links de forma proporcional por marco de entrega ou alteração material. Incluir esta consulta nas retomadas e no diagnóstico de falha, sem repetir auditoria de todos os CPs quando basta a lição referenciada.
- **Segurança:** não anexar segredos, valores, URLs presigned, logs brutos privados ou preços. Procedimentos de segurança são descritos por etapas e pré-condições, não por valores reais; usar apenas mecanismos autorizados.
- **Registro de atualização:** data, novas/alteradas LL, checkpoint/commit/decisão, breve motivação. Não duplicar changelog normativo; alterações deste arquivo são de conhecimento, não modificam a governança automaticamente.

### Modelo para nova entrada

~~~markdown
### LL-NNN

**Título pesquisável** — *Estado*

- **Situação:** contexto, sintoma e impacto; data ou etapa.
- **Tratamento / resultado:** ação, evidência e limitações; separar causa observada de hipótese.
- **Lição reutilizável:** pré-condições, ação recomendada e quando parar/revalidar; o que não repetir.
- **Evidência:** links para checkpoint, registro de decisão, incremento, run/PR quando pertinente.
- **Recorrências/atualizações (se houver):** data, mudança e nova evidência.
~~~

## Fontes e cobertura desta consolidação

- [Catálogo e ponteiro de handoffs](../../archive/handoffs/asset/README.md): CP01 a CP111, 111 snapshots integralmente recuperados do commit base `b3c137c6e56cbab0c93d47425972d4ded468a835`; catálogo por temas, não transcrição. Cada CP está ligado nas lições que dele derivam. Freshness documental: 23/23 refs CP111 idênticas antes da consolidação.
- [Reconstrução histórica](../../archive/historical-reconstruction/README.md), [RH](../../archive/historical-reconstruction/HISTORICAL_REGISTER.md), [MRT](../../archive/historical-reconstruction/TRACEABILITY_MATRIX.md) e [RPD](../../archive/historical-reconstruction/PENDING_DIVERGENCES.md): baseline RH-0001–0166, SRC-0001–0020, RPD-0008/0009 resolvidos; a síntese não reinterpreta decisões específicas de outros módulos (em especial Microcaps RH-0128–0157).
- [Política de credenciais](../../01-governanca/CPS_POLITICA_OPERACIONAL_CREDENCIAIS_DE_HOMOLOGACAO.md), [Autonomia e autoridade documental](../../01-governanca/CPS_POLITICA_AUTONOMIA_OPERACIONAL_E_AUTORIDADE_DOCUMENTAL.md), [Neon Free e backup](../../01-governanca/CPS_POLITICA_INFRAESTRUTURA_NEON_FREE_E_BACKUP.md) e [Proporcionalidade](../../01-governanca/CPS_POLITICA_PROPORCIONALIDADE_E_SIMPLIFICACAO.md).
- D1-001: [Execution Freeze](../../03-componentes/24-asset/experimental/P1/P1_EXECUTION_FREEZE_RECORD.md), [DEV quantitativo](../../03-componentes/24-asset/experimental/P1/P1_DEV_QUANTITATIVE_RECORD.md), [adjudicação DEV](../../03-componentes/24-asset/experimental/P1/P1_DEV_HUMAN_REVIEW_ADJUDICATION.md), [preflight HOLDOUT](../../03-componentes/24-asset/experimental/P1/P1_HOLDOUT_PREFLIGHT_RECORD.md), [Decision Record](../../03-componentes/24-asset/experimental/P1/P1_FINAL_DECISION_RECORD.md) e [pós-mortem](../../03-componentes/24-asset/experimental/P1/P1_POSTMORTEM_AND_REDESIGN_PROPOSAL.md).
- D1-002: [documentos de implementação pinados no CP109](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/tree/3ff5ee7ac3a88829b2527ffe04bf02a5a762ddc0/03-componentes/24-asset/experimental/P1/D1-002) — recuperados 59 dos 67 arquivos nomeados TECHNICAL_INCREMENT_01–67 e três relatórios NEON_HOMOLOGATION_01–03 neste ref. Os incrementos 54–60 e 66 não foram localizados nesses caminhos nessa ref nem na main; as respectivas ocorrências estão registradas nos CP96–102 e CP108, consultados. [Procedimento de credenciais CP56](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/blob/323712bf5fc5def1c43692a0a8caf461f089077c/03-componentes/24-asset/experimental/P1/D1-002/TECHNICAL_INCREMENT_14.md), [plano técnico CP109](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/blob/3ff5ee7ac3a88829b2527ffe04bf02a5a762ddc0/03-componentes/24-asset/experimental/P1/D1-002/ANALYTICAL_TECHNICAL_VALIDATION_PLAN.md), [decisão de simplificação](../../03-componentes/24-asset/experimental/P1/D1-002/OPERATIONAL_SIMPLIFICATION_DECISION.md), [decisão de persistência](../../03-componentes/24-asset/experimental/P1/D1-002/ANALYTICAL_OUTPUT_PERSISTENCE_DECISION.md) e [adjudicação gaps](../../03-componentes/24-asset/experimental/P1/P1_D1_002_DEV_GAP_ADJUDICATION.json).
- Limite: o catálogo consolida as ocorrências materiais encontradas na documentação persistida examinada, agregando recorrências. Não é inventário de cada mensagem, tentativa de UI ou detalhe não registrado; ausência de entrada não prova que um problema nunca ocorreu. Não se realizou nova execução técnica ou mudança de infraestrutura para elaborar o documento.

## Histórico de atualização

| Data | Entradas | Base / motivação |
|---|---|---|
| 2026-12-31 | LL-001–LL-052 | Criação solicitada pelo proprietário após recorrência do impedimento Neon CP110–111; consolidação CP01–CP111 e documentação técnica. |
| 2026-12-31 | LL-027, LL-053 | CP113: dois resets/custódias Control confirmados; recusa GitHub de novo environment DEV registrada como aberta. |
| 2026-12-31 | LL-053 | CP114: contraprova com DEV Verify, cotejo documentação Free pública e rota REST administrativa proposta; causa aberta. |
| 2026-12-31 | LL-053 | CP115: criação e proteção REST dos cinco environments confirmadas; PAT revogado. Solução comprovada, causa UI indeterminada. |

| 2026-12-31 | LL-027, LL-028 | CP116: custódia SQL 7/7, autenticação por conector e equivalência de privilégios, runtime TLS pendente. |

| 2026-12-31 | LL-054 | CP119: primeira role stage falhou sem causa específica; ensaio encerrado de modo seguro, diagnóstico dirigido offline. |

| 2026-12-31 | LL-054 | CP120: diagnóstico offline, códigos sanitizados e regressões; causa original indeterminada, novo ensaio sujeito a autorização. |

| 2026-12-31 | LL-054 | CP122: diagnóstico seguro localizou evidência TLS server-side incompatível com proxy Neon; escopo fechado, correção offline pendente. |

| 2026-12-31 | LL-054 | CP123: evidência TLS cliente corrigida, testes offline PASS; prova conectada pendente, novo ensaio sujeito a autorização. |

| 2026-12-31 | LL-054 | CP125: terceiro ensaio conectado PASS, correção TLS comprovada, reconciliação e fechamento; causa #1 indeterminada. |

| 2026-12-31 | LL-055 | CP129: custódia RO dedicada e runner inativo na branch existente, sem reset/novo ambiente ou intervenção manual; autenticação formal pendente. |

| 2027-01-01 | LL-056 | CP133: execução formal DEV 12/12, seleção global INCONCLUSIVE; distinção entre conclusão operacional e elegibilidade metodológica, RESULT privado preservado. |
| 2027-01-01 | LL-056 | CP135: diagnóstico dirigido concluído, distinção entre suporte, indeterminação, aplicabilidade e capacidade; sem revisão oportunista dos critérios. |
| 2027-01-01 | LL-056 | CP136: mapeamento contextual e paramétrico dos bloqueios, leitura exclusiva de evidência preservada. |
| 2027-01-01 | LL-056 | CP137: avaliação prospectiva documental, distinção entre adequação funcional, suporte e capacidade, sem alteração do desenho congelado. |
| 2027-01-01 | LL-056 | CP138: prova sintética dirigida PASS, fronteiras e composição global confirmadas; diagnóstico real separado proposto. |

| 2027-01-01 | LL-056 | CP139: diagnóstico causal DEV limitado, distinção entre oportunidade, exposição e suporte; seleção formal preservada, revisão prospectiva proposta. |

| 2027-01-01 | LL-056 | CP140: proposta de revisão focal prospectiva, baseline e stop rule preservadas; pendente de decisão, sem execução. |

| 2027-01-01 | LL-056 | CP141: viabilidade condicional, calendário candidato sem margem amostral, HEAD-only/adiamento a deliberar. |

| 2027-01-01 | LL-056 | CP142: HEAD-only 64/64 PASS, disponibilidade resolvida, risco amostral permanece; alternativa A recomendada. |

| 2027-01-01 | LL-056 | CP143: adiamento D1 aprovado, matriz de independência modular e proposta focal D3 temporal, sem piloto formal. |

| 2027-01-01 | LL-056 | CP144: especificação candidata D3 temporal, baseline robusta causal e casos sintéticos, sem implementação/executar P3. |

| 2027-01-01 | LL-056 | CP145: unidade D3 temporal isolada 20/20 PASS, P0 replay reutilizado; erro de helper de teste corrigido sem alterar expectativa (nome do campo alternativo), distinguir prova técnica sintética de homologação empírica. |

| 2027-01-01 | LL-056 | CP146: fechamento técnico-sintético D3 aprovado; D5 especificação independente e referência causal anterior ao movimento, sem execução ou homologação; não transferir parâmetros entre dimensões. |

| 2027-01-01 | LL-056 | CP147: D5 implementação isolada 20/20 PASS; referência causal, aritmética assinada, restart P0, ausência por medida; não homologar empiricamente. |

| 2027-01-01 | LL-056 | CP148: fechamento técnico-sintético D5 aprovado, contrato condicional D2 e casos artificiais; ausência de referência não é espaço livre; não confundir geometria com validade estrutural. |

| 2027-01-01 | LL-056 | CP149: D2 condicional 20/20 PASS offline, causalidade/restart P0, sem promover cobertura de fixture ou geometria a validade estrutural. |

| 2027-01-01 | LL-056 | CP150: encerramento sintético D2 aprovado; D4-Core especificação condicional, distinção de proxy e evidência observada e causalidade intrabar; 20 casos propostos, sem execução. |

| 2027-01-01 | LL-056 | CP151: D4-Core condicional 20/20 PASS offline, proxy/derived, referência antecedente, abstinência e restart P0; não P5 formal. |

| 2027-01-01 | LL-056 | CP152: D4-Core encerrado tecnicamente; contrato O1–O6 e eixos independentes, representação/consumo preservando ausência e lifecycle; sem execução. |

| 2027-01-01 | LL-056 | CP153: O1–O6/CSE 12/12 PASS offline, snapshot único, inconsistência, suspensão e ausência; sem avaliador, gate ou CSE runtime. |

| 2027-01-01 | LL-056 | CP154: Output/CSE encerrado tecnicamente, contrato síntese condicional, papéis/conflitos e não compensação, 16 casos propostos não executados. |

| 2027-01-01 | LL-056 | CP155: síntese semântica condicional 16/16 PASS, lineage/gates/conflitos e abstinência, não P6 formal nem classificação real. |

| 2027-01-01 | LL-042 | CP170: recorrência do socket pós-Content-Length, versão corrigida CP79/CP89 reutilizada, 22/22 testes dirigidos, nova tentativa exige autorização própria. |

| 2027-01-02 | LL-044 | CP171: falha no par 97 após 96 verificações; proposta raw-first para evitar perda de evidência e inventário iterativo. |

| 2027-01-02 | LL-044 | CP172: inventário raw-first completo privado, 132/132 integridade, uma rejeição nova isolada; decisão de quarentena sem reacquisition. |

| 2027-01-02 | LL-045 | CP173: corpus expandido preparado e recomputado; lacunas sincronizadas, densidade ≠ suporte/independência, adjudicação pendente. |

| 2027-01-02 | LL-056 | CP178: execução expandida única COMPLETE e INCONCLUSIVE global, resultado e diagnóstico privados; stop rule A/revisão prospectiva recomendados, sem nova execução ou promoção. |

| 2027-01-02 | LL-057 | CP185/188/189: recorrência de desvio de trajetória registrada; CP190 formalização transversal e integração ao template canônico, sem retomada do trabalho técnico. |
