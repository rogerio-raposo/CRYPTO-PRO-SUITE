# Asset PRO — Ficha única de desenho e viabilidade da avaliação prospectiva
Data: 2027-01-01 (Recife). WORKING / NÃO NORMATIVO / VIABILIDADE CONDICIONAL.
Etapa 55, ASSET-P1-D1-002, Incremento 98. Base CP140, main 14ec0893fe0eccdba0c75c29a93a8c5f1b82a672.
Decisão expressa do proprietário: "Aprovo a alternativa B, com a alternativa A como regra de encerramento. Prossiga." Aprova direção e investigação documental/metadata-only; não aprova novo desenho congelado, alteração de critérios, execução analítica ou D1-003.

## 1. Escopo, pergunta e resultado
Investigar se existe amostra prospectivamente qualificável, razoável em exposição e custo, para uma única rodada focal nos termos CP140. Identificar por calendário sem consultar preços, resultados, corpus privado, Neon ou fases reservadas. Resultado: **VIABILIDADE CONDICIONAL / NO-GO para execução analítica agora**. Há intervalo candidato documental; existência e suficiência dos arquivos e ausência de exposição prévia especificamente analítica ainda não comprovadas. Risco material: duas janelas dão exatamente oito células por timeframe, sem margem para perda de suporte. Não recomendar novo experimento até resolução dos itens de viabilidade. Nenhuma decisão de lock ou P1.

## 2. Reconciliação de calendários e exposição anterior

| Período UTC (meses inclusivos) | Evidência | Disposição |
|---|---|---|
| 2020 out–dez | prefixo DEV 002 | já utilizado; não usar como nova pontuação |
| 2021 jan–jun | DEV 001 e 002 | excluído de nova pontuação, prefixo permitido se conforme regras |
| 2021 jul–2022 fev | não pontuado nos calendários CP10/CP19/DF-01; ausente dos 224 pares do manifesto de elegibilidade 002 | candidato documental, não homologado |
| 2022 mar–mai | prefixo DEV 002 | já utilizado; não pontuar como novo |
| 2022 jun–nov | DEV 001 e 002 | excluído |
| 2022 dez | prefixo DEV 002 | excluído |
| 2023 jan–dez | VAL 001, DEV 002 | excluído |
| 2024 jan–dez | HOLDOUT 001; out–dez reservado como prefixo VAL 002 | excluído de tuning/pontuação nova |
| 2025 jan–dez | VAL 002; P0 Q1 BTC tratou dados técnicos, não D1 novo | reservado, sem acesso |
| 2026 jan–out | HOLDOUT 002 | reservado, sem acesso |
| 2026 nov–dez | somente 61 dias completos até referência 2027-01-01; fora do calendário 002, não consta manifesto | insuficiente para 90d sem ampliar calendário futuro; não usar como pontuação agora |

CP01–09 examinados no escopo de calendário (P0 CP07/08 Q1/2025); CP10 períodos 001; CP19–20/DF-01/Operational Criteria 002. Manifesto P1_D1_002_SOURCE_ELIGIBILITY.json, runner 48f0da14fd9f84856b07ab60f94bd3800158c407, conferidos 224 pares únicos (56 meses × 4 ativos), 0/32 pares da janela candidata e 12/12 pares do prefixo inicial abr–jun/2021 presentes no registro de HEAD de 2026-12-23. Ausência da lista não demonstra ausência do arquivo no provedor. Não há prova exaustiva contra análise D1 em outros trabalhos; verificar metadados de referências/execuções pertinentes, sem consultar outputs. Auditoria HEAD anterior cobre só os meses listados. Tentativa de consultar catálogo público pela pesquisa não retornou listagem acessível; não houve leitura de ZIP ou checksum, nem confirmação de disponibilidade nova. Não houve acesso a preços, cotação, RESULT ou históricos analíticos.

## 3. Ficha de desenho candidata (proposta; ainda não congelada)

- Universo: BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT, Binance Spot 1h nativo, 4h/1d causalmente derivados, mesmas regras P0/DF-01. Sem troca de ativos, fontes, famílias, grade ou métodos.
- Regra calendário: tomar integralmente o intervalo de oito meses não pontuado identificado entre janelas anteriores, dividir em duas metades de quatro meses civis completos, sem observar preços ou resultados. Períodos comuns a todos ativos; UTC [início,fim exclusivo), prefixos causais até 90d, não pontuados. Não usar janela pós-resultado, não deslocar calendário se faltar suporte.
- Bloco C1: 2021-07-01 a 2021-11-01, 123 dias; 123 candles 1d/738 candles 4h esperados. Prefixo 2021-04-02 a 2021-07-01 (já observado no DEV histórico, somente inicialização causal, não evidência independente).
- Bloco C2: 2021-11-01 a 2022-03-01, 120 dias; 120 candles 1d/720 candles 4h esperados. Prefixo 2021-08-03 a 2021-11-01, sobreposto à pontuação C1, exclusivamente inicialização. Janelas pontuadas disjuntas, dependência temporal/entre ativos reconhecida; independência operacional de saídas D1 anteriores, não independência estatística nem ignorância histórica de preços.
- 32 pares ativos/mês novos (ZIP+CHECKSUM = 64 HEAD); 12 pares prefixo inicial já listados, evidência HEAD anterior reutilizável no escopo documental; caso futura aquisição autorizada, revalidar checksum integridade e origem conforme contrato. Total 44 pares únicos para os dois blocos e prefixos, com 88 HEAD se todos rechecados. 23.328 barras 1h pontuadas esperadas (4 × 243 ×24), 31.968 barras 1h físicas esperadas incluindo prefixo inicial de 90d, sem duplicar sobreposição; não são contagens observadas. Prefixo posterior sobreposto não aumenta a amostra.
- Unidade original ativo × bloco × TF: 8 células por timeframe, 16 no total. Mínimo por célula: 90 barras 1d / 540 barras 4h para densidade e cobertura; folga teórica no calendário 33 e 30 dias respectivamente, não garantia de continuidade/estrutura. Reset por ilha, sem bridging/imputação, censura e prefixos preservados. Durante preparação eventual, avaliar continuidade por metadados de inventário derivados de ingestão autorizada, não inferir gaps pelo tamanho do ZIP. Não pontuar prefixo, não escolher ilhas por resultado.
- Referência/seleção original exigem >=8 células válidas e >=3 ativos por agregado; neste desenho necessário 8/8 válidas, uma perda em métrica obrigatória invalida agregado. Folds leave-one-asset-out teóricos 6 células/3 ativos, mínimo 4/2, mas condição plena de 8/3 continua mandatória. Não usar 16 células dos dois TF combinadas, ilhas ou prefixos como observações extras. As 16 células originais por TF tinham margem maior; não se alega equivalência de robustez. Este risco é material dada a insuficiência prévia e razão para não autorizar rodada apenas por disponibilidade de ZIP.
- Sem ampliar grade: 114 detectores, até 324 perfis integrados conforme elegibilidade, mesmos 18 q/b/m, limites, matching, Pareto e revisão R1. Não reinterpretar RESULT antigo ou combinar com célula nova para inflar suporte. Se desenho elaborado depois, manter resultado original e identidade de nova avaliação distintos; definir papel da nova amostra e bandas antes de acessar, não tratá-la simultaneamente como tuning e verificação independente de escolha nela feita. Uso de DEV antigo somente como diagnóstico de desenho, candidatos não selecionados formalmente no CP139.

## 4. Matriz de alterações e evidência necessária

| Requisito | Disposição proposta | Evidência/pendência |
|---|---|---|
| Hard blockers / fixtures claras / P0 | intactos | reutilizar CP127/138/139; testes diferenciais só se nova implementação alterar saída |
| Exposição por célula e ilha | enriquecer diagnóstico obrigatório agregado sem mudar célula de inferência | inventário, barras, prefixo conectado, censura, causa de insuficiência; sem acesso novo nesta etapa |
| Oportunidade estrutural | separar observabilidade do insumo de oportunidade condicionada ao detector; sem ground truth real, causa indeterminada | referência sintética existente independente; predicado real não circular deverá ser formalizado antes de amostra, se indispensável; não alegar ausência do mercado a partir da ausência de swing |
| Suporte/qualidade | mínimos e NA/INCONCLUSIVE originais, CL02/03, sem relaxar agrega 8/3 ou pares 5/5 | risco de zero margem; demonstrar viabilidade de exposição sem predecidir resultado |
| Pareto e capacidade | teto original, sem pesos, sem fill, ausência de suporte não vira estabilidade | trade-offs e decisão de escopo só se exigida antes de lock |
| Human Review / gates | limites R1 e elegibilidade vigentes, sem casos artificiais | reutilizar fluxos existentes; nenhuma intervenção manual para mera verificação |
| Fases e identidade | D1-002 formal imutável, VAL/HOLDOUT reservados, desenho distinto somente se aprovado | sem novo experimento ou freeze agora |

## 5. Viabilidade operacional e alternativas de calendário

Metadados existentes não provam disponibilidade dos 32 pares novos. O conector GitHub permite ler/publicar documentação mas não expôs mecanismo HEAD específico para o catálogo; o catálogo público pela pesquisa não retornou listagem útil. Não executar workflow, buscar corpos, adaptar transporte ou aceder a Neon nesta etapa. Recomenda-se, sob decisão substantiva única, qualificação HEAD-only limitada a 64 verificações (32 ZIP+32 CHECKSUM), reutilizando padrão homologado CP20 em escopo explicitamente autorizado, sem credencial adicional nem acesso reservado; verificar auditoria de exposição anterior por metadata de repositórios/execuções, sem outputs. HEAD PASS não garante checksum verdadeiro, continuidade, ausência de exposição ou suporte de eventos. Se ferramenta disponível não executar HEAD, não substituir por GET; informar bloqueio e escolher A ou adiar. Nenhuma duração de runner, cobrança ou saldo de plano foi medida. Pretensão custo adicional zero, não criar ambientes, segredos, repositórios ou compute permanente. Confirmar capacidade operacional somente quando execução material cogitada. Nenhum pedido de tarefa manual agora.

Opção futura para obter terceira janela com folga amostral: 2027-02-01 a 2027-06-01 UTC (120 dias, prefixo de até 90d a partir de 2026-11-03, fora HOLDOUT). Em 2027-01-01 a janela é futura, portanto indisponível; arquivos e exposição não qualificados. Se combinar com os dois blocos candidatos, 12 células/TF, margem aritmética de quatro, condicionada a >=3 ativos e cada métrica; dependência temporal não desaparece. Não se propõe abrir a reserva nem aguardar automaticamente. Datas meramente prospectivas, não congeladas ou aprovadas. Nenhuma fonte comum pré-out/2020 demonstrada nos registros examinados; não presumir dados suficientes nem ampliar retrospectivamente. Não substituir ativos ou fazer busca seletiva de períodos favoráveis.

## 6. Decisão recomendada (uma deliberação, sem microgates)
- **Não iniciar nova execução agora.** Viabilidade documental parcial, risco amostral alto, contagem prevista não garante suporte e inexistência de nova evidência de mercado. B mantém direção aprovada; A stop rule aprovada.
- Opção B imediata limitada: autorizar somente verificação metadata-only de elegibilidade dos 32 novos pares e auditabilidade de ausência de saídas D1 anteriores, com 64 HEAD no máximo e nenhuma consulta a preços/RESULT. Não compromete execução nem lock. Se mesmo após essa verificação a amostra de oito células/TF não justificar o risco, não executar; avaliar A/adiamento, ou considerar com autorização futura a terceira janela previamente definida. Se falta de elegibilidade ou custo desproporcional, aplicar A sem buscar alternativas indefinidamente. Se aprovado desenho posterior, única rodada, stop se INCONCLUSIVE, sem nova iteração automática.
- Opção A agora: adiar a avaliação adicional ou simplificar explicitamente escopo, sem declarar D1 homologado; permitir planejamento de outros componentes dentro de respectivas autorizações, preservar métodos e evidências. Não é autorização de desenvolvimento fora do escopo atual.

Fontes: [CP10](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-03_CP10.md), [CP19](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP19.md), [CP20](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-23_CP20.md), [CP140](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP140.md), DF-01/CL01–03 e manifesto em [runner 48f0da14](https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/tree/48f0da14fd9f84856b07ab60f94bd3800158c407/03-componentes/24-asset/experimental/P1). Nenhum parâmetro, critério, código, dado, infraestrutura, gate ou status P1/OES alterado. DF-QA-001 permanece backlog.
