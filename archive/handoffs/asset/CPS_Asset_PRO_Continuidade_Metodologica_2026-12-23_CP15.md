# CRYPTO PRO SUITE
## Asset PRO — Registro de Continuidade Metodológica

**Data do checkpoint:** 2026-12-23
**Checkpoint:** CP15
**Checkpoint anterior:** CP14
**Status:** documento de continuidade de conversa; **não normativo**
**Escopo:** Asset PRO — Metodologia Geral
**Ponteiro operacional de continuidade:** `archive/handoffs/asset/README.md`

# 1. Marco CP15

- P0 = PASS; P1 Design Freeze = Revision 03; P1 Execution Freeze = Original + Revision 01.
- DEV Candidate Lock = 18; VAL quantitativo, Human Review e adjudicação = COMPLETE.
- VAL Provisional Lock = CREATED — 2 candidatos; cadeia verificada.
- HOLDOUT preflight offline = PASS.
- HOLDOUT formal = NOT EXECUTED / operational authorization pending.
- No HOLDOUT analytical data accessed.

# 2. Identidades congeladas

- Specification: ASSET-P1-D1-SPEC-REV03
- Code: ASSET-P1-D1-CODE-0.1.1 (analytical commit 920db7af28d2ec1d1d5791829a7980079525a221)
- Data: ASSET-P1-DATA-0.2.0
- Metrics-reference: `280dd3554cf567c14dc305c4d6b37be63af4489f168b3763693d2cc3b97cd494`
- DEV Candidate Lock: `39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`
- VAL Provisional Lock: `be676e5a127e68c4f2339b13e7fd52a26ffe94dab8fc2a5c8a13ddb7471fb65d`
- VAL Human Review: `f22ba91489389f4350fc002fecef95a275d12978fbbd8c3695e809babe863d57`
- Remanescentes: M1-TF4H-w2-q0.25-b0-m2; M3-TF1D-MEDIAN_TR-n10-k2.5-q0.25-b0-m2.

# 3. Decisão de amostragem prévia ao Holdout

Usuário aprovou preservar o caso mediano cronológico e omitir o caso de discordância. Um perfil por timeframe: não existe par elegível. Omitir a discordância explicitamente; escolher a janela causal mediana por timestamp entre as elegíveis restantes (mediana inferior se N par); máximo oito casos selecionados de 16 previstos. Janelas e causalidade congeladas, ausência de janela explicitada. Pairwise: NOT_APPLICABLE, não PASS. Alias R01 e mapping separado, mas identidade inferível, portanto limitação efetiva de blinding documentada. Single-human-reviewer mode diagnóstico.

# 4. Preflight e implementação

Registro: `03-componentes/24-asset/experimental/P1/P1_HOLDOUT_PREFLIGHT_RECORD.md`.

Branch de preparação: `execution/asset-p1-holdout-preflight`; commit `3540caf3146571c365062de997f52684671020de`.
Cinco arquivos novos; não houve modificação do código analítico congelado. Oito fixtures de amostragem e oito células de orquestração sintética, repetição determinística, equivalência de serialização e controles negativos PASS. Regressão original e corrigida PASS; hash completo corrigido difere apenas pelo hash do pacote anonimizado, hash causal reproduzido. Ver detalhes e limitação do artefato histórico no registro.

Workflow preparado é manual-only, sem push trigger; zero runs disparados. O fluxo real ainda não executado nem registrado na default branch. Nenhum candle ou output real HOLDOUT acessado.

# 5. Ponto exato de retomada

## Etapa 50 — Execução formal HOLDOUT (após autorização operacional)

1. Aplicar Freshness Gate, confirmar cadeia e commit de preparação.
2. Após autorização expressa, ativar um disparo controlado para o workflow preparado (workflow_dispatch deve ser registrado na default branch ou estabelecer gatilho de execução específico, como em VAL; preservar conteúdo controlado).
3. Verificar locks antes de acesso, reconstruir exclusivamente oito conjuntos HOLD-01/HOLD-02, validar contra manifests congelados; rodar oito células só com candidato elegível; gerar resultados de bandas individuais e pacote de review com omissões registradas.
4. Stop obrigatório após quantitativo e geração do pacote; não emitir P1-PASS nem retunar. Completar Human Review diagnóstica de HOLDOUT, adjudicar e emitir decisão final P1 somente na etapa seguinte.

**Fim CP15**
