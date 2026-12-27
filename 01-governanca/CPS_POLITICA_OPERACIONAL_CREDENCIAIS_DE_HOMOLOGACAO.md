# CPS — Política operacional de credenciais de homologação

**Status:** vigente por decisão expressa do proprietário do projeto  
**Aprovada e aplicável a partir de:** 2026-12-27  
**Escopo:** CRYPTO PRO SUITE — homologações e ensaios técnicos em ambientes de teste segregados, incluindo Asset PRO / Neon HOM04.  
**Natureza:** governança operacional transversal; não altera a arquitetura constitucional, regras metodológicas, critérios de validação ou versão formal dos módulos.

## 1. Princípio de proporcionalidade

Adequar os controles de credenciais à finalidade, ao escopo e ao risco do ambiente. A segurança não deve gerar retrabalho recorrente sem benefício proporcional. A unidade de gestão das credenciais de teste é o **ciclo de homologação**, e não cada tentativa ou execução individual.

## 2. Regra vigente

1. Uma credencial de teste válida e autorizada, armazenada no cofre adequado e limitada ao ambiente de homologação, deve permanecer disponível até a conclusão bem-sucedida do respectivo ciclo.
2. O segredo correspondente permanece no cofre entre tentativas, correções, reexecuções e pausas de diagnóstico. Resultados FAIL, HOLD, erro transitório ou interrupção não implicam revogação ou exclusão automática.
3. A mesma credencial deve ser reutilizada nas tentativas subsequentes do ciclo, enquanto válida e com escopo adequado. Não exigir recriação do segredo, rotação ou nova aprovação a cada tentativa exclusivamente por causa de uma falha técnica.
4. Com a homologação concluída com sucesso, encerrar o ciclo: remover o segredo de teste e revogar a credencial. Proceder também ao encerramento quando houver abandono ou cancelamento formal do ciclo.
5. Se a credencial expirar, tornar-se inadequada ao escopo, apresentar suspeita de comprometimento ou houver alteração material de risco, interromper o uso e tratar a situação específica; revogar/substituir quando necessário. Não prolongar automaticamente a validade nem manter chaves comprometidas para preservar a continuidade.
6. Esta política rege a decisão operacional do CPS e não substitui permissões do provedor, controles externos de segurança ou autorizações necessárias para novos destinos e escopos.

## 3. Controles preservados

- Usar credenciais de teste de privilégio mínimo, com validade definida, sem credenciais administrativas ou de produção.
- Manter segredos somente em cofres apropriados, com escopo declarado; não registrar valores em chat, repositório, artefatos, logs ou parâmetros públicos.
- Restringir o acesso ao ambiente e às referências autorizadas; manter separação de ambientes, dados sintéticos e demais proibições vigentes.
- Registrar metadados não sensíveis de emissão, escopo, validade, estado e encerramento quando relevantes à continuidade; não duplicar a operação de limpeza a cada tentativa.
- Preservar a capacidade de interrupção conservadora de um ensaio diante de falha, sem confundir a interrupção com a conclusão do ciclo.

## 4. Aplicação imediata — Asset PRO / Neon HOM04

A credencial S3 nova, após emissão e armazenamento autorizado, poderá permanecer no secret de ambiente `CPS_HOM04_STORAGE_CONFIG` do cofre `cps-neon-hom04-synthetic`, restrito à branch `experiment/asset-p1-d1-002-neon-hom04-runner` do repositório Suite, durante a sequência de testes sintéticos da homologação HOM04. Os escopos de storage são limitados ao necessário e o bucket deve permanecer privado. Não se aplica a OES, dados reais, VAL/HOLDOUT ou credenciais administrativas.

A obrigação de remover o segredo e revogar a credencial imediatamente após cada tentativa registrada nos CP37–CP39 fica superada prospectivamente por esta política. Os checkpoints anteriores são preservados como histórico; não se reativam credenciais já revogadas. O encerramento ocorrerá após sucesso do ciclo ou nas exceções da seção 2. Os gates e critérios de sucesso não são alterados.

## 5. Registro da decisão

Em 2026-12-27, o proprietário do CRYPTO PRO SUITE determinou que credenciais e segredos de homologação não sejam removidos entre tentativas e sejam mantidos até os testes terminarem com sucesso, por proporcionalidade e redução do retrabalho operacional. A aplicação é prospectiva e transversal dentro do escopo desta política.
