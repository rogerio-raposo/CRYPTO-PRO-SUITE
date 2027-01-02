# CPS — Protocolo de Controle de Aderência ao Objetivo

**Status:** vigente por aprovação expressa do proprietário do CRYPTO PRO SUITE (“Concordo. Formalize.”, 2027-01-02).
**Data:** 2027-01-02 (Recife).
**Escopo:** transversal ao desenvolvimento do CRYPTO PRO SUITE — módulos, componentes, metodologia, documentação, experimentos, Data Feed e infraestrutura, inclusive quando mantidos em repositórios próprios.
**Natureza:** diretriz de governança operacional. Complementa as políticas de [Autonomia Operacional e Autoridade Documental](CPS_POLITICA_AUTONOMIA_OPERACIONAL_E_AUTORIDADE_DOCUMENTAL.md) e [Proporcionalidade e Simplificação do Desenvolvimento](CPS_POLITICA_PROPORCIONALIDADE_E_SIMPLIFICACAO.md). Não altera Constituição, metodologia, status de homologação, versão formal, gates, freezes, segregação de dados ou autorizações existentes. Não se aplica automaticamente a outros projetos, como OES.

## 1. Finalidade

Preservar não só onde o trabalho parou, mas **por que existe, qual resultado pretende alcançar e em que condições poderá ser concluído**. O agente responsável deve manter o trabalho aderente à finalidade, aos requisitos e à trajetória aprovados. Uma entrega intermediária não implica conclusão do objetivo superior. Uma hipótese, descoberta ou dificuldade não autoriza automaticamente abrir outra frente, alterar o escopo ou promover um resultado a estado normativo.

Priorizar funcionalidade, qualidade, integridade científica e segurança, com complexidade proporcional. Simplificação é meio, não objetivo substituto, salvo quando explicitamente aprovada como objetivo e delimitada pelos requisitos de qualidade. Este protocolo não impede revisão de trajetória justificada: exige que desvios materiais sejam deliberados e rastreáveis, em vez de implícitos.

## 2. Base de acompanhamento (usar documentos existentes)

Para cada objetivo ativo e material, identificar no plano, relatório, registro decisório, issue ou documento já utilizado:

| Elemento | Informação mínima |
|---|---|
| Objetivo aprovado | Resultado pretendido e finalidade; referência da decisão vigente (não apenas título da etapa). |
| Escopo aprovado | Inclui/exclui, requisitos, dependências, restrições, autorizações e limites de execução. |
| Critérios de conclusão | Entregas ou condições verificáveis e evidência necessária; distinguir conclusão técnica, metodológica e operacional, quando pertinentes. |
| Estado de acompanhamento | Cumprido no escopo, parcial, pendente ou impedido, com referência à evidência e lacuna concreta. Pausado é estado operacional ortogonal, não conclusão. |
| Controle de trajetória | Próxima ação e sua contribuição à lacuna/objetivo, incluindo decisão material necessária ou exceção, quando houver. |

Não criar obrigatoriamente novo documento, ID, matriz, serviço, workflow, autoridade, rotina de aprovação ou gate. Usar a forma mínima proporcional: breve referência e estado no plano/handoff em tarefas simples; registro vivo ou matriz vinculada em objetivos complexos com várias entregas, somente quando necessário. Não duplicar o conteúdo de uma fonte canônica; referenciar sua versão/identidade e registrar mudanças. Se o objetivo, escopo ou critério estiver indefinido, não inventar: recuperar a decisão na hierarquia documental existente e, se materialmente necessário, solicitar a definição ao proprietário no fluxo de decisão já aplicável.

## 3. Aplicação durante o desenvolvimento

- **Na partida ou retomada:** aplicar o [Template Canônico](../archive/historical-reconstruction/CPS_Template_Abertura_Conversa_Modulo.md), Freshness Gate e diagnóstico existentes. Recuperar objetivo aprovado, referência, escopo, critérios de conclusão, estado/progresso e lacunas. Verificar que o próximo passo do handoff realmente contribui para o objetivo vigente. Se houver inconsistência, respeitar a autoridade documental e não retomar uma trajetória indevida pelo simples fato de estar escrita no último checkpoint.
- **Durante a execução e antes de uma entrega material:** confrontar a ação pretendida e o resultado com a lacuna específica e o objetivo; reutilizar evidência válida, considerar limitações e registrar progresso real. Se surgir oportunidade futura fora do objetivo, registrar no backlog ou conhecimento existente, sem deslocar a prioridade ou abrir automaticamente frente paralela. Não repetir checagens formais por microatividade; atualizar o acompanhamento na cadência das entregas/checkpoints já previstos.
- **Ao encontrar impedimento:** investigar dentro do escopo autorizado, distinguir causa, limitação da evidência e possível alternativa. Resolver autonomamente quando dentro do objetivo e autorizações. Se não for possível preencher uma condição, registrar a pendência/impedimento e alternativas justificadas; não declarar conclusão para evitar o impasse.
- **Ao concluir:** demonstrar o atendimento dos critérios do objetivo aprovado, distinguir evidência técnica/sintética/diagnóstica/empírica quando aplicável e registrar ressalvas. Se algum critério permanece aberto, o objetivo conserva esse estado; conclusão parcial, pausa, adiamento ou encerramento excepcional por decisão do proprietário não equivalem a satisfação integral. Apresentar a decisão de encerramento na instância existente quando requerida, sem novo microgate.

## 4. Autonomia e mudança material

| Situação | Conduta |
|---|---|
| Ação contribui diretamente para objetivo e critérios vigentes e está autorizada | Prosseguir autonomamente, sem confirmação redundante. |
| Dificuldade, ajuste operacional ou investigação dentro do escopo | Tratar proporcionalmente; preservar restrições e documentar efeito material. |
| Descoberta útil a outro objetivo, melhoria futura ou pendência periférica | Registrar como oportunidade/backlog, sem mudar a trajetória aprovada. |
| Mudança material do objetivo, escopo, critérios de conclusão, metodologia/gates, prioridade ou sequência com impacto nas condições de conclusão | Explicitar motivo e evidência, diferença em relação à situação vigente, benefício/risco, impacto nas pendências, alternativas e recomendação; solicitar decisão expressa antes de executar o desvio. Preservar o objetivo anterior e registrar eventual substituição/adiamento. |
| Estado pausado, bloqueado por autorização específica ou instrução para aguardar | Respeitar a pausa/limite. Não iniciar nova ação pelo protocolo. |

A autorização de uma etapa intermediária não é automaticamente autorização para a seguinte quando esta introduz escopo, dados, risco ou decisão metodológica novos. A autorização de investigar uma proposta não é a aprovação de sua adoção. O protocolo preserva autonomia operacional dentro do trabalho aprovado e não concede novas permissões; controles e decisões canônicas específicas continuam aplicáveis.

## 5. Continuidade, rastreabilidade e transição

O repositório canônico e a hierarquia documental são fonte de verdade. O documento de acompanhamento fornece visibilidade, não substitui a fonte aprovada e não é um segundo ponteiro operacional. Integrar o protocolo ao template, diagnósticos, checkpoints imutáveis e registros de lições aprendidas existentes.

Na transição entre conversas, identificar o objetivo superior e a atividade subordinada, as condições ainda não satisfeitas, a evidência existente reutilizável e o próximo passo compatível. Não substituir silenciosamente objetivo, estado ou autoridade por novo checkpoint. Correções de handoff seguem política de imutabilidade vigente. Antes de declarar uma frente encerrada, diferenciar “atividade intermediária concluída” de “objetivo concluído”.

Se a proposta de próxima ação divergir do caminho aprovado, corrigir o encaminhamento, preservar as entregas válidas e indicar o impacto. Registrar lição reutilizável quando um desvio ocorrer; não abrir investigação metodológica apenas para elaborar o registro.

A implantação documental se aplica imediatamente ao trabalho futuro no CPS, inclusive na retomada dos módulos por seu template canônico; não reabrir atividades concluídas, migrar retroativamente todos os handoffs, iniciar ações em outros repositórios ou sistemas, nem criar novas autorizações. A primeira aplicação é o [registro permanente CP179](../04-conhecimento/44-licoes-aprendidas/ASSET_PRO_ACOMPANHAMENTO_PERMANENTE_CP179.md) e a correção do [CP189](../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-02_CP189.md): o Asset PRO permanece pausado por instrução anterior. Formalizar a diretriz transversal não autoriza retomar o D1. A eficácia depende de sua aplicação efetiva em retomadas e decisões; esta publicação não afirma uma garantia técnica de impedir todos os desvios futuros.
