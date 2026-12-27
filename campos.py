"""Campos de cada cadastro, na ordem do manual.

Formato: (coluna, rótulo, tipo, opções). Tipos: texto, longo, data, datahora, hora, numero,
inteiro, sim, lista, multi, ref (liga a outro cadastro) e secao (só um subtítulo).
Para criar um campo novo: acrescente a coluna no banco e uma linha aqui.
"""


def S(titulo):
    return (None, titulo, "secao")


AREAS = ["Cível", "Empresarial", "Consumidor", "Penal", "Trabalhista", "Previdenciário", "Família e sucessões",
         "Imobiliário", "Tributário", "Administrativo", "Contratos", "Outro"]
PROCEDIMENTOS = ["Ordinário", "Sumário", "Especial", "Juizado Especial", "Execução", "Cumprimento de sentença",
                 "Inquérito ou investigatório", "Administrativo", "Extrajudicial", "Outro"]
STATUS_ATENDIMENTO = ["Inicial", "Em análise", "Aguardando documentos", "Convertido em contrato",
                      "Não contratado", "Encerrado"]
PRIORIDADES = ["Normal", "Urgente", "Prazo em curso"]
DECLARACAO = ["Não solicitada", "Solicitada", "Entregue para assinatura", "Assinada pelo cliente",
              "Assinada pelo representante", "Recebida em formato físico", "Recebida em formato eletrônico",
              "Pendente de assinatura", "Não apresentada", "Necessário atualizar"]
CLASSIFICACOES = ["", "Processo não protocolado", "Não protocolado com pendência documental",
                  "Não protocolado com pendência financeira", "Não protocolado com pendência documental e financeira",
                  "Pronto para protocolo", "Processo já protocolado", "Atendimento sem contratação",
                  "Atendimento encerrado"]
ETAPAS = ["Em elaboração", "Aguardando protocolo", "Protocolado aguardando distribuição", "Distribuído",
          "Aguardando citação ou intimação", "Em prazo para manifestação", "Audiência designada",
          "Aguardando perícia", "Sentenciado", "Em recurso", "Em cumprimento de sentença", "Em execução",
          "Suspenso", "Arquivado", "Encerrado", "Cancelado ou não recomendado"]
FORMAS_PAGAMENTO = ["Pix", "Transferência bancária", "Depósito bancário", "Cartão de crédito", "Cartão de débito",
                    "Boleto", "Dinheiro", "Cheque", "Outro"]
MEIOS = ["", "Telefone", "WhatsApp", "E-mail", "Mensagem", "Presencial", "Videoconferência", "Outro"]
SIGILO = ("sigilo", "Sigilo (Restrito: só advogados)", "lista", ["Normal", "Restrito"])
ARQUIVADO = ("arquivado", "Arquivado", "sim")

PESSOAS = [
    S("Identificação"),
    ("tipo", "Tipo", "lista", ["Pessoa física", "Pessoa jurídica", "Espólio", "Condomínio", "Associação", "Outro"]),
    ("nome", "Nome completo ou razão social *", "texto"), ("nome_social", "Nome social", "texto"),
    ("nome_fantasia", "Nome fantasia", "texto"), ("cpf_cnpj", "CPF ou CNPJ", "texto"),
    ("rg", "RG ou identificação", "texto"), ("orgao_expedidor", "Órgão expedidor/UF", "texto"),
    ("data_nascimento", "Nascimento ou constituição", "data"), ("estado_civil", "Estado civil", "texto"),
    ("profissao", "Profissão ou atividade", "texto"), ("nacionalidade", "Nacionalidade", "texto"),
    ("representante_nome", "Representante legal", "texto"),
    ("representante_documento", "CPF/documento do representante", "texto"),
    ("inscricao", "Inscrição estadual/municipal", "texto"),
    S("Endereço e contatos"),
    ("endereco", "Endereço", "texto"), ("numero", "Número", "texto"), ("complemento", "Complemento", "texto"),
    ("bairro", "Bairro", "texto"), ("cidade", "Cidade", "texto"), ("estado", "Estado", "texto"),
    ("cep", "CEP", "texto"), ("pais", "País", "texto"), ("telefone", "Telefone principal", "texto"),
    ("telefone2", "Telefone secundário", "texto"), ("whatsapp", "WhatsApp", "texto"),
    ("email", "E-mail principal", "texto"), ("email2", "E-mail secundário", "texto"),
    ("melhor_horario", "Melhor horário para contato", "texto"),
    ("forma_contato", "Formas de comunicação autorizadas", "multi", ["Telefone", "WhatsApp", "E-mail", "Mensagem", "Outro"]),
    S("Informações complementares"),
    ("como_conheceu", "Como conheceu o escritório", "texto"), ("indicado_por", "Indicado por", "texto"),
    ("prioritario", "Atendimento prioritário", "sim"), ("acessibilidade", "Idioma ou acessibilidade", "texto"),
    ("conflito_interesses", "Conflito de interesses identificado", "longo"),
    ("autoriza_dados", "Autorizou o tratamento e armazenamento dos dados", "sim"),
    ("fonte_informacao", "Fonte da informação", "lista", ["", "Cliente", "Documento", "Consulta pública", "Processo", "Outra"]),
    ("confirmacao", "Grau de confirmação", "lista", ["", "Confirmado", "Informado pelo cliente", "Pendente de confirmação"]),
    ("observacoes", "Observações administrativas", "longo"), ARQUIVADO,
]

ATENDIMENTOS = [
    S("Identificação do atendimento"),
    ("data_hora", "Data", "datahora"), ("forma", "Forma", "lista", ["", "Presencial", "Telefone", "WhatsApp", "Videoconferência", "E-mail", "Outro"]),
    ("atendente", "Atendente", "texto"), ("advogado_id", "Advogado responsável", "ref", "perfis"),
    ("status", "Status", "lista", STATUS_ATENDIMENTO), ("prioridade", "Prioridade", "lista", PRIORIDADES),
    ("origem", "Origem", "texto"), ("data_retorno", "Data prevista para retorno", "data"),
    ("resumo", "Resumo do problema", "longo"), SIGILO,
    S("Natureza da causa e procedimento"),
    ("areas", "Natureza da causa", "multi", AREAS), ("area_outra", "Especificar (outra)", "texto"),
    ("procedimentos", "Procedimento", "multi", PROCEDIMENTOS), ("procedimento_outro", "Especificar (outro)", "texto"),
    ("procedimento_confirmado", "Procedimento confirmado pelo advogado", "sim"),
    S("Relato e objetivo"),
    ("relato", "Relato dos fatos (anexos na tela Anexos)", "longo"),
    ("objetivo", "O que o cliente pretende obter", "longo"), ("pedidos", "Pedidos ou providências solicitadas", "longo"),
    ("existe_prazo", "Existe prazo informado pelo cliente?", "texto"),
    ("risco_direito", "Existe risco de perda de direito?", "texto"),
    ("tentativa_solucao", "Houve tentativa administrativa ou extrajudicial?", "texto"),
    ("acordos_anteriores", "Acordos, pagamentos, notificações ou reclamações anteriores", "texto"),
    ("testemunhas", "Há testemunhas?", "texto"), ("preservar", "Bens, valores ou documentos a preservar", "texto"),
    ("desejo", "O cliente deseja", "multi", ["Ajuizar ação", "Apresentar defesa", "Negociar", "Recorrer", "Executar", "Apenas orientação"]),
    ("entregas_por", "Informações e documentos entregues por", "lista", ["", "Todos os clientes", "Apenas um dos clientes"]),
    S("Triagem"),
    ("triagem", "Resultado da triagem", "multi", ["Contratação imediata", "Analisar documentos", "Consulta ou pesquisa adicional",
                                                "Tentativa de acordo", "Obter informação externa", "Não recomendado assumir",
                                                "Cliente não retornou", "Atendimento encerrado"]),
    ("orientacao", "Orientação fornecida ao cliente", "longo"),
    ("proximo_responsavel", "Responsável pelo próximo passo", "texto"), ("proximo_passo", "Data do próximo passo", "data"),
    S("Declaração de veracidade (documento assinado: tela Anexos)"),
    ("declaracao_status", "Situação da declaração", "multi", DECLARACAO),
    ("declaracao_motivo", "Motivo da solicitação ou observações", "texto"),
    ("declaracao_solicitada_em", "Solicitada em", "data"), ("declaracao_entregue_em", "Entregue para assinatura em", "data"),
    ("declaracao_assinada_em", "Assinada em", "data"), ("declaracao_recebida_em", "Recebida pelo escritório em", "data"),
    ("declaracao_local", "Nome do arquivo ou local de armazenamento", "texto"),
    ("declaracao_conferida_por", "Responsável pela conferência da assinatura", "texto"),
    ("declaracao_observacao", "Observação sobre a declaração", "longo"),
    S("Encerramento do atendimento"),
    ("classificacao", "Classificação após a conclusão (obrigatória para concluir)", "lista", CLASSIFICACOES),
    ("motivos_encerramento", "Motivos do encerramento", "multi", [
        "Contratado", "Não contratado", "Desistência do cliente", "Falta de documentos", "Falta de pagamento",
        "Ausência de retorno", "Encaminhamento a outro profissional", "Não recomendado assumir",
        "Prazo incompatível", "Solucionado sem contratação", "Outro motivo"]),
    ("detalhe_encerramento", "Motivo detalhado", "longo"), ("data_encerramento", "Data do encerramento", "data"),
    ("encerrado_por", "Responsável pelo encerramento", "texto"), ("cliente_comunicado", "Cliente comunicado", "sim"),
    ("comunicacao_data", "Data da comunicação", "data"), ("comunicacao_forma", "Forma da comunicação", "texto"),
    ("encaminhado", "Houve encaminhamento", "sim"), ("encaminhado_para", "Profissional ou órgão", "texto"),
    ("encaminhado_contato", "Contato ou referência", "texto"),
    ("documentos_devolvidos", "Documentos devolvidos ao cliente", "lista", ["", "Sim", "Não", "Não se aplica"]),
    ("observacoes_finais", "Observações finais", "longo"), ARQUIVADO,
]

CASOS = [
    S("Demanda"),
    ("titulo", "Título (ex.: Silva x Loja Y - cobrança) *", "texto"),
    ("atendimento_id", "Atendimento de origem", "ref", "atendimentos"),
    ("area", "Área do Direito", "lista", AREAS), ("medida", "Tipo de medida pretendida", "texto"),
    ("foro", "Foro, comarca ou órgão provável", "texto"), ("valor_causa", "Valor da causa (R$)", "numero"),
    ("prioridade", "Prioridade", "lista", PRIORIDADES), ("etapa", "Situação processual", "lista", ETAPAS),
    ("responsavel_id", "Responsável principal", "ref", "perfis"), ("substituto_id", "Responsável substituto", "ref", "perfis"),
    ("revisor_id", "Revisor", "ref", "perfis"), SIGILO,
    S("Preparação e protocolo pendente"),
    ("preparacao", "Andamento da preparação", "multi", ["Minuta iniciada", "Minuta em revisão", "Aguardando assinatura",
                                                    "Aguardando pagamento de custas", "Pronto para protocolo"]),
    ("solicitado_em", "Cliente solicitou a medida em", "data"), ("aceito_em", "Escritório aceitou em", "data"),
    ("prazo_informado", "Prazo informado ou identificado (legal/contratual)", "texto"),
    ("data_limite", "Data limite", "datahora"), ("providencia", "Providência necessária", "texto"),
    ("pendencia_protocolo", "Pendência que impede o protocolo", "texto"),
    ("data_prevista", "Data prevista para conclusão", "data"),
    ("conferencia_final_por", "Conferência final realizada por", "texto"),
    ("motivo_atraso", "Motivo de eventual atraso", "texto"), ("comunicacao_cliente", "Comunicação enviada ao cliente", "texto"),
    S("Protocolo (antes, anexe o comprovante na tela Anexos)"),
    ("numero_processo", "Número do processo", "texto"), ("data_protocolo", "Data do protocolo", "data"),
    ("hora_protocolo", "Hora do protocolo", "hora"), ("tribunal", "Órgão ou tribunal", "texto"),
    ("comarca", "Comarca ou subseção", "texto"), ("vara", "Vara, turma ou órgão julgador", "texto"),
    ("classe", "Classe processual", "texto"), ("assunto", "Assunto principal", "texto"),
    ("segredo_justica", "Segredo de justiça", "sim"), ("justica_gratuita", "Justiça gratuita", "lista", ["Não", "Sim", "Em análise"]),
    ("meio_processo", "Eletrônico ou físico", "lista", ["", "Eletrônico", "Físico"]), ("link_consulta", "Link de consulta", "texto"),
    ("protocolado_por", "Responsável pelo protocolo", "ref", "perfis"),
    ("motivo_transferencia", "Motivo da transferência de aba", "texto"),
    S("Outros"),
    ("declaracao_status", "Declaração de veracidade", "multi", DECLARACAO),
    ("observacoes", "Observações", "longo"), ARQUIVADO,
]

VINCULOS = [
    ("pessoa_id", "Pessoa *", "ref", "pessoas"), ("lado", "Lado", "lista", ["Cliente", "Parte contrária"]),
    ("papel", "Papel", "lista", ["", "Cliente principal", "Coautor", "Litisconsorte", "Representante", "Responsável financeiro",
                                "Interessado", "Herdeiro", "Sócio", "Pessoa jurídica representada", "Réu", "Requerido",
                                "Executado", "Devedor", "Empregador", "Fornecedor", "Seguradora", "Órgão público",
                                "Responsável solidário", "Terceiro interessado", "Outro"]),
    ("caso_id", "Caso", "ref", "casos"), ("atendimento_id", "Atendimento", "ref", "atendimentos"),
    ("arquivado", "Desvinculado (arquivado)", "sim"),
]

DOCUMENTOS = [
    ("descricao", "Documento *", "texto"), ("caso_id", "Caso", "ref", "casos"),
    ("atendimento_id", "Atendimento", "ref", "atendimentos"),
    ("situacao", "Situação", "lista", ["Faltante", "Entregue", "Devolvido", "Dispensado"]),
    ("obrigatorio", "Obrigatório para o protocolo", "sim"), SIGILO,
    S("Quando falta"),
    ("motivo", "Por que é necessário", "texto"), ("responsavel_providenciar", "Responsável por providenciar", "texto"),
    ("pedido_em", "Pedido ao cliente em", "data"), ("prazo_entrega", "Prazo para entrega", "data"),
    ("consequencia", "Consequência da não entrega", "texto"),
    S("Quando entregue (mencionar não é entregar)"),
    ("entregue_em", "Data de entrega / recebimento", "data"), ("entregue_por", "Entregue por", "texto"),
    ("meio_entrega", "Meio de entrega", "texto"), ("tipo_arquivo", "Tipo do arquivo ou documento físico", "texto"),
    ("quantidade", "Quantidade de páginas ou arquivos", "inteiro"),
    ("formato", "Original ou cópia", "lista", ["", "Original", "Cópia", "Fotografia", "Captura de tela", "Reprodução digital"]),
    ("legivel", "Legível", "sim"), ("conferido", "Conferência realizada", "sim"), ("conferido_por", "Conferido por", "texto"),
    ("recebido_por", "Recebido por", "texto"), ("local_armazenamento", "Local de armazenamento", "texto"),
    ("devolvido_em", "Devolvido em", "data"), ("observacoes", "Observações", "longo"), ARQUIVADO,
]

PRAZOS = [
    ("tipo", "Tipo", "lista", ["Prazo", "Movimentação", "Audiência", "Reunião", "Tarefa"]),
    ("descricao", "Descrição *", "texto"), ("caso_id", "Caso", "ref", "casos"),
    ("atendimento_id", "Atendimento", "ref", "atendimentos"),
    ("data_final", "Data final ou do compromisso", "data"), ("hora", "Horário", "hora"),
    ("responsavel_id", "Responsável", "ref", "perfis"), ("status", "Status", "lista", ["Pendente", "Concluído", "Cancelado"]),
    S("Movimentação e prazo"),
    ("data_publicacao", "Publicação ou disponibilização", "data"), ("data_ciencia", "Ciência do escritório", "data"),
    ("orgao", "Órgão responsável", "texto"), ("prazo_iniciado", "Prazo iniciado em", "data"),
    ("providencia", "Providência necessária / próxima providência", "texto"), ("concluido_em", "Concluído em", "data"),
    ("documento_produzido", "Documento produzido", "texto"), ("revisao", "Revisão realizada", "texto"),
    ("comunicacao_cliente", "Comunicação enviada ao cliente", "texto"),
    S("Audiência, reunião ou compromisso (ata: tela Anexos)"),
    ("local_link", "Local ou link", "texto"), ("participantes", "Participantes", "texto"),
    ("documentos_necessarios", "Documentos necessários", "texto"), ("testemunhas", "Testemunhas", "texto"),
    ("orientacoes", "Orientações transmitidas ao cliente", "longo"), ("resultado", "Resultado", "longo"),
]

COMUNICACOES = [
    ("pessoa_id", "Cliente *", "ref", "pessoas"), ("caso_id", "Caso", "ref", "casos"),
    ("atendimento_id", "Atendimento", "ref", "atendimentos"), ("data_hora", "Data", "datahora"),
    ("meio", "Meio", "lista", MEIOS), ("contato_por", "Quem fez o contato", "texto"),
    ("pessoa_contatada", "Pessoa contatada", "texto"), ("assunto", "Assunto", "texto"),
    ("resumo", "Resumo da conversa", "longo"), ("documento", "Documento enviado ou recebido", "texto"),
    ("prazo_informado", "Prazo informado", "texto"), ("confirmou_recebimento", "Recebimento confirmado", "sim"),
    ("proxima_acao", "Próxima ação", "texto"), ARQUIVADO,
]

CONTRATOS = [
    S("Contrato (assinado e aditivos: tela Anexos)"),
    ("caso_id", "Caso *", "ref", "casos"), ("numero", "Número do contrato", "texto"),
    ("situacao", "Situação", "lista", ["Não assinado", "Enviado ao cliente", "Assinado pelo cliente",
                                       "Assinado por todos", "Aditivo necessário", "Rescindido", "Encerrado"]),
    ("modalidade", "Modalidade combinada", "lista", [
        "Somente valor fixo à vista", "Valor fixo parcelado", "Somente porcentagem ao final",
        "Valor inicial mais porcentagem", "Mensalidade", "Consulta ou atendimento avulso", "Êxito",
        "Adiantamento para despesas", "Modelo combinado", "Outro"]),
    ("motivo_alteracao", "Motivo da alteração de modalidade", "texto"),
    ("objeto", "Área ou objeto contratado", "texto"), ("advogado_responsavel", "Advogado ou sociedade responsável", "texto"),
    ("forma_assinatura", "Forma de assinatura", "lista", ["", "Física", "Eletrônica"]), ("testemunhas", "Testemunhas", "texto"),
    ("data_assinatura", "Data da assinatura", "data"), ("data_inicio", "Início dos serviços", "data"),
    ("data_fim", "Vencimento do contrato", "data"), ("condicao_encerramento", "Condição de encerramento", "texto"),
    ("servicos_incluidos", "Serviços incluídos", "longo"), ("servicos_excluidos", "Serviços não incluídos", "longo"),
    ("regras_rescisao", "Regras de rescisão", "longo"), ("regras_despesas", "Despesas, custas, diligências e deslocamentos", "longo"),
    ("regras_contas", "Prestação de contas e recebimento de valores", "longo"), ("local_arquivo", "Local do arquivo assinado", "texto"),
    S("Valor fixo"),
    ("valor_fixo", "Valor fixo total (R$)", "numero"), ("entrada", "Entrada ou valor inicial (R$)", "numero"),
    ("correcao", "Correção monetária", "texto"), ("multa", "Multa por atraso", "texto"), ("juros", "Juros por atraso", "texto"),
    ("desconto", "Desconto à vista (R$)", "numero"), ("condicao_desconto", "Condição do desconto", "texto"),
    S("Porcentagem"),
    ("percentual", "Percentual (%)", "numero"), ("base_calculo", "Base de cálculo", "texto"),
    ("incide_sobre", "Incide sobre", "lista", ["", "Valor bruto", "Valor líquido", "Principal", "Acordo", "Condenação", "Benefício"]),
    ("momento_vencimento", "Momento do vencimento", "texto"), ("condicao_exito", "Condição de exigibilidade", "texto"),
    ("incide_futuras", "Incide sobre parcelas futuras", "sim"), ("incide_acordo", "Incide sobre acordo", "sim"),
    ("incide_juros", "Incide sobre juros e correção", "sim"), ("incide_sucumbencia", "Incide sobre sucumbência", "sim"),
    ("comprovacao", "Como comprovar o valor recebido pelo cliente", "texto"),
    ("valor_base_estimado", "Base estimada do resultado (R$)", "numero"),
    ("valor_base_recebido", "Base efetivamente recebida (R$)", "numero"),
    S("Forma de pagamento e cobrança"),
    ("formas_pagamento", "Formas de pagamento", "multi", FORMAS_PAGAMENTO),
    ("periodicidade", "Periodicidade", "lista", ["", "Única", "Mensal", "Quinzenal", "Semanal", "Outra"]),
    ("dia_vencimento", "Dia de vencimento", "inteiro"), ("carencia", "Carência (qual?)", "texto"),
    ("data_renegociacao", "Data da renegociação", "data"), ("nova_condicao", "Nova condição", "texto"),
    ("ultima_cobranca", "Última cobrança enviada em", "data"), ("forma_cobranca", "Forma da cobrança", "texto"),
    ("situacao_financeira", "Situação financeira", "lista", ["Regular", "Em atraso", "Renegociada", "Encerrada"]),
    ("negociacao", "Descrição livre da negociação", "longo"), ("observacoes", "Observações e acordos", "longo"),
]

PARCELAS = [
    ("contrato_id", "Contrato *", "ref", "contratos"), ("numero", "Número", "inteiro"),
    ("tipo", "Tipo", "lista", ["Parcela", "Entrada", "Percentual de êxito", "Mensalidade", "Consulta", "Outro"]),
    ("referencia", "Referência", "texto"), ("vencimento", "Vencimento *", "data"), ("valor", "Valor previsto (R$) *", "numero"),
    ("situacao", "Situação", "lista", ["Ativa", "Cancelada", "Renegociada", "Devolvida"]), ("observacoes", "Observações", "longo"),
]

PAGAMENTOS = [
    ("parcela_id", "Parcela *", "ref", "v_parcelas"), ("data_hora", "Data do recebimento", "datahora"),
    ("valor", "Valor recebido (R$) *", "numero"), ("acrescimos", "Do total, juros e multa (R$)", "numero"),
    ("desconto", "Desconto concedido (R$)", "numero"), ("forma", "Forma", "lista", ["", *FORMAS_PAGAMENTO]),
    ("pagador", "Pagador", "texto"), ("banco", "Banco, operadora ou carteira", "texto"),
    ("agencia_conta", "Agência e conta (se necessário)", "texto"), ("chave_pix", "Chave Pix", "texto"),
    ("transacao", "Número da transação, boleto ou comprovante", "texto"), ("recebido_por", "Recebido por", "texto"),
    ("conferido_por", "Conferido por", "texto"), ("observacoes", "Observações", "longo"), ("estornado", "Estornado", "sim"),
]

DESPESAS = [
    ("caso_id", "Caso *", "ref", "casos"), ("natureza", "Natureza", "lista", ["Despesa", "Adiantamento do cliente"]),
    ("tipo", "Tipo", "lista", ["", "Custas judiciais", "Diligência", "Cópias", "Autenticação", "Deslocamento", "Correios",
                              "Taxa", "Correspondente", "Tradução", "Outro"]),
    ("descricao", "Descrição ou finalidade *", "texto"), ("valor", "Valor (R$) *", "numero"), ("data", "Data", "data"),
    ("pago_por", "Pago pelo cliente ou escritório", "lista", ["Escritório", "Cliente"]), ("quem_pagou", "Quem pagou (nome)", "texto"),
    ("reembolsavel", "Haverá reembolso", "sim"), ("reembolso_pedido_em", "Reembolso solicitado em", "data"),
    ("reembolsado_em", "Reembolsado em", "data"),
    S("Somente para adiantamento"),
    ("abate_honorarios", "Será abatido dos honorários", "sim"), ("usa_em_despesas", "Será usado em despesas", "sim"),
    ("exige_contas", "Exige prestação de contas", "sim"), ("prestado_contas", "Contas prestadas", "sim"),
    ("forma_devolucao", "Forma de devolução do saldo", "texto"),
    ("cancelada", "Cancelada", "sim"),
]

# chave: tabela; (título, campos, colunas da lista, perfis que veem a tela)
FERIADOS = [
    ("data", "Data *", "data"), ("descricao", "Descrição *", "texto"),
    ("tribunal", "Vale para (Todos ou a sigla: TJPE, TRF5, TRT6)", "texto"), ARQUIVADO,
]

LISTAS = [
    ("area", "Área do Direito", "lista", ["Todas", *AREAS]), ("tipo", "Tipo", "lista", ["Documento", "Tarefa"]),
    ("descricao", "Descrição *", "texto"), ("dias", "Prazo em dias", "inteiro"), ARQUIVADO,
]

ADVOGADOS = "administrador,advogado"
DINHEIRO = "administrador,advogado,financeiro"
OPERACAO = "administrador,advogado,atendimento,estagiario"
TODOS = "administrador,advogado,financeiro,atendimento,estagiario"
LEITORES = TODOS + ",correspondente,consulta"
CADASTROS = {
    "feriados": ("Feriados e dias sem expediente", FERIADOS, ["data", "descricao", "tribunal"], ADVOGADOS),
    "listas": ("Listas por tipo de ação", LISTAS, ["area", "tipo", "descricao", "dias"], ADVOGADOS),
    "pessoas": ("Clientes e partes contrárias", PESSOAS, ["nome", "cpf_cnpj", "telefone", "email", "cidade"], TODOS),
    "atendimentos": ("Atendimentos", ATENDIMENTOS, ["data_hora", "areas", "status", "prioridade", "advogado_id", "data_retorno"], OPERACAO),
    "casos": ("Demandas e processos", CASOS, ["titulo", "numero_processo", "etapa", "responsavel_id"], LEITORES),
    "vinculos": ("Participantes", VINCULOS, ["pessoa_id", "lado", "papel", "caso_id", "atendimento_id"], TODOS),
    "documentos": ("Documentos", DOCUMENTOS, ["descricao", "situacao", "obrigatorio", "caso_id", "prazo_entrega", "conferido"], OPERACAO),
    "prazos": ("Prazos, movimentações e agenda", PRAZOS, ["data_final", "tipo", "descricao", "caso_id", "status", "responsavel_id"], LEITORES),
    "comunicacoes": ("Comunicações com o cliente", COMUNICACOES, ["data_hora", "pessoa_id", "meio", "assunto", "proxima_acao"], OPERACAO),
    "contratos": ("Contratos de honorários", CONTRATOS, ["caso_id", "situacao", "modalidade", "valor_fixo", "percentual"], DINHEIRO),
    "parcelas": ("Parcelas", PARCELAS, ["contrato_id", "tipo", "referencia", "vencimento", "valor", "situacao"], DINHEIRO),
    "pagamentos": ("Pagamentos recebidos", PAGAMENTOS, ["data_hora", "parcela_id", "valor", "forma", "pagador", "estornado"], DINHEIRO),
    "despesas": ("Despesas, custas e adiantamentos", DESPESAS, ["data", "caso_id", "natureza", "descricao", "valor", "prestado_contas"], DINHEIRO),
}
