# Batista & Costa Advocacia: controle do escritório

## Colocar para funcionar
1. No Supabase, crie um projeto **novo** (região São Paulo). Se você já rodou a versão anterior do `banco.sql`, crie outro projeto.
2. Em **SQL Editor**, cole todo o `sql/banco.sql` e clique em **Run**.
3. Em **Authentication**, desative o cadastro público (*Allow new users to sign up*).
4. Em **Authentication > Users**, crie o login dos dois sócios.
5. No SQL Editor, libere os dois como administradores (troque os e-mails):

       update public.perfis set perfil = 'administrador', ativo = true
       where id in (select id from auth.users where email in ('socio1@exemplo.com', 'socio2@exemplo.com'));

6. Copie `.streamlit/secrets.toml.exemplo` para `.streamlit/secrets.toml` e preencha com a URL e a chave **publishable** (nunca a secret).
7. No terminal, dentro da pasta: `pip install -U -r requirements.txt` e `streamlit run app.py`.

## Manter o banco ativo (GitHub Actions)
O plano grátis do Supabase pausa projetos com pouca atividade em 7 dias.
1. No **SQL Editor** do Supabase, rode `sql/manter_ativo.sql` (não apaga dados).
2. No GitHub, crie um repositório **privado** com o conteúdo desta pasta na raiz. A pasta `.github` precisa ir junto. Nunca envie o `secrets.toml`.
3. No repositório: **Settings > Secrets and variables > Actions > New repository secret**. Crie `SUPABASE_URL` e `SUPABASE_KEY` (chave publishable).
4. Na aba **Actions**, abra **Manter o banco ativo** e clique em **Run workflow**. Deve terminar em verde.

Se a execução falhar, o GitHub costuma avisar por e-mail. Se o repositório for público, o GitHub desativa o agendamento após 60 dias sem atividade.

## Roteiro de teste (use dados inventados)
Para incluir, use o botão **➕ Novo** (abre uma janela). Para editar, marque a linha na lista.
| # | O que fazer | O que deve acontecer | Manual |
|---|---|---|---|
| 1 | Cadastro rápido com parte contrária | Cria cliente, ficha e participantes | 19 |
| 2 | Pessoas: completar o cadastro; repetir o mesmo CPF em outro | Recusa o duplicado | 2, 3 |
| 3 | Atendimentos: completar a ficha e tentar encerrar sem classificação | Bloqueia | 4 |
| 4 | Demandas: criar a demanda a partir da ficha; em Participantes, incluir um coautor | Aparece na aba 4 | 2.4, 8 |
| 5 | Documentos: um obrigatório como Faltante; marcar "Pronto para protocolo" | Bloqueia até entregar e conferir | 5 |
| 6 | Termos para assinar: baixar os três | Word preenchido com o logotipo | 12 a 14 |
| 7 | Anexos: enviar a declaração assinada e baixar | Link válido por 60 segundos | 5.3 |
| 8 | Contrato com valor fixo, entrada e percentual; Gerar parcelas | Entrada + parcelas | 6, 7 |
| 9 | Pagamento parcial; percentual de êxito; despesa e adiantamento | Saldos no Fechamento financeiro | 7.5 a 7.8 |
| 10 | Informar número do processo sem comprovante; depois anexar e repetir | Bloqueia, depois vai para a aba 5 | 9, 16.1 |
| 11 | Prazos: um vencido, uma audiência, uma movimentação e uma tarefa sem responsável | Aparecem no Painel | 9.3, 10, 15 |
| 12 | Comunicações: registrar um contato | Fica no histórico | 11 |
| 13 | Abas: usar os filtros | Listas mudam | 16 |
| 14 | Histórico e exportação | Mostra quem criou, alterou e viu | 17 |
| 15 | Calendário: criar, abrir um evento, usar "Só os meus" | Cores por urgência | 9.3, 10 |
| 16 | Nova demanda: cadastrar o cliente dentro da própria janela | Cliente já fica selecionado | 2 |
| 17 | Clicar em um cliente ou processo | Abre a ficha completa | 8 |
| 18 | Busca no alto do menu; F5; Trocar senha | Encontra, continua logado, troca | 17 |
| 19 | Intimações > Buscar agora; abrir uma e criar o prazo | Prazo aparece no calendário | 10 |
| 20 | Calculadora de prazos com um caso já conferido por vocês | Mesma data | 10 |
| 21 | Imprimir uma lista e uma ficha; gerar procuração e recibo | Arquivos preenchidos | 12 |
| 22 | Criar um login de teste e entrar com ele | Pede uma senha nova antes de abrir |
| 23 | Redefinir a senha desse login | Volta a pedir a troca |
| 24 | Sincronizar com o Google Agenda; concluir um prazo | Aparece na agenda; ganha ✅ |
| 25 | Abrir no celular: menu, calendário e um cadastro | Menu fecha sozinho; calendário em lista |

Em **Usuários** dá para testar os outros perfis com um terceiro login de teste.

## Avisos de prazo por e-mail
Todo dia, por volta das 7h, o GitHub envia um e-mail ao **responsável** quando um prazo, audiência, reunião, tarefa ou limite de protocolo entra em **7, 3, 1 dia**, no **dia** e, uma vez, quando **vence**. Sem responsável, vai para os administradores. Registro restrito vai sem o conteúdo.
1. No **SQL Editor**, rode `sql/avisos_prazos.sql` (não apaga dados).
2. Ainda no SQL Editor, rode `select public.novo_token_avisos();` e copie o resultado. É uma senha: não envie a ninguém.
3. Escolha o Gmail que vai enviar (de preferência um só do escritório). Na conta Google, ative a **verificação em duas etapas** e crie uma **senha de app**.
4. Nos *secrets* do repositório (os mesmos do item anterior), crie `AVISOS_TOKEN`, `SMTP_USUARIO` (o Gmail), `SMTP_SENHA` (a senha de app) e, se já publicou o sistema, `SISTEMA_URL`.
5. Em **Actions > Avisar prazos por e-mail > Run workflow**, marque **teste** e rode. O e-mail chega na própria conta que envia.
6. Crie um prazo para hoje com responsável e rode de novo **sem** marcar teste.

Os logins do sistema precisam ser e-mails de verdade. O horário do GitHub pode atrasar e uma execução pode falhar: o aviso é um apoio, não substitui a conferência das intimações.

## Recuperar senha por código
Para o "Esqueci minha senha" funcionar:
1. No Supabase, em **Authentication > Emails > SMTP Settings**, ative o SMTP próprio: servidor `smtp.gmail.com`, porta `587`, usuário e remetente = o Gmail acima, senha = senha de app.
2. No modelo **Reset password**, coloque o código no texto, por exemplo: `Seu código para trocar a senha: {{ .Token }}`

Trocar a senha estando logado (botão **Trocar senha**) não precisa disso.

## Intimações, andamentos, calculadora e listas
1. No **SQL Editor**, rode `sql/versao3.sql` depois do `avisos_prazos.sql` (não apaga dados).
2. No sistema, em **Usuários**, preencha o número e a UF da OAB de cada advogado.
3. **Intimações (DJEN):** o robô diário busca os últimos 7 dias e avisa por e-mail. Há também o botão **Buscar agora**. O serviço pode recusar acessos de fora do Brasil (o GitHub e o Streamlit Cloud ficam fora). Se o robô falhar, use o botão com o sistema rodando no computador do escritório. O diário não traz todas as comunicações.
4. **Andamentos (DataJud), desligado por padrão.** O termo de uso do CNJ (https://datajud-wiki.cnj.jus.br/api-publica/termo-uso/) só permite uso **não comercial**. Leiam e decidam. Para ativar, copie a chave pública da página de Acesso da wiki para o secret `DATAJUD_CHAVE` no GitHub e no `secrets.toml`. Processos sigilosos não são consultados.
5. **Calculadora:** já considera os feriados nacionais, o recesso e o calendário do TJPE de 2027. Cadastrem em **Feriados** os municipais, as suspensões e os de outros tribunais. Confiram sempre o resultado.
6. **Listas por ação:** ao criar uma demanda, o sistema cria os documentos e tarefas da área. Os documentos entram como **obrigatórios**: para protocolar, entregue e confira, ou marque como *Dispensado*. Edite em **Listas por ação**.

## Documentos prontos e impressão
- **Documentos para assinar** gera procuração, contrato e recibo em Word. Os modelos são **genéricos: revisem antes de usar**. Para usar os de vocês, substitua os arquivos em `assets/modelos`, mantendo os campos `{{nome}}`, `{{cpf_cnpj}}`, `{{endereco}}` etc.
- Os botões **Imprimir (PDF)** baixam o PDF; abra e use Ctrl+P.

## Backup automático (GitHub)
Todo domingo o GitHub copia os dados e anexos, criptografa e guarda por 30 dias.
1. Crie os secrets `SUPABASE_SECRET_KEY` (chave **secret**) e `BACKUP_SENHA` (16 caracteres ou mais; guarde também fora do GitHub, sem ela o backup não abre).
2. A chave secret ignora todas as regras de acesso. Mantenha o repositório **privado**, com verificação em duas etapas nas contas do GitHub. Se preferirem não guardar essa chave lá, não criem esses secrets e rodem `python backup.py` à mão.
3. Em **Actions > Backup semanal > Run workflow**, teste. Baixe o arquivo em *Artifacts* e abra com:

       openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in backup.tar.gz.enc -out backup.tar.gz

4. O plano grátis do GitHub tem espaço limitado para esses arquivos: acompanhe o uso se os anexos crescerem.

## Criar logins pelo sistema
Em **Usuários > ➕ Novo login**, o administrador cria o acesso com uma senha provisória. No primeiro acesso o sistema **obriga** a pessoa a criar a própria senha; até lá o login não enxerga nenhum dado.
Em **🔑 Redefinir senha**, o administrador define outra senha provisória, encerra as sessões da pessoa e a troca volta a ser obrigatória. Isso exige o `sql/versao4.sql`.

Para o botão aparecer, acrescente no `secrets.toml` (e nos *Secrets* do Streamlit Cloud, se publicado):

    SUPABASE_SECRET_KEY = "a chave secret do projeto"

Essa chave ignora todas as regras de acesso. Ela fica só no servidor, mas quem tiver o arquivo ou o painel de publicação tem acesso a tudo. Não envie a ninguém e não suba o `secrets.toml` para o GitHub. O cadastro público no Supabase pode continuar desativado.

## Google Agenda
Os prazos, audiências, compromissos e limites de protocolo são copiados para uma agenda do Google. É **só do sistema para o Google**: o que for alterado lá não volta. Registro restrito vai sem descrição e sem o nome do caso; os demais levam descrição, caso e número do processo.

1. No **SQL Editor** do Supabase, rode `sql/versao4.sql` (depois do `versao3.sql`).
2. Em https://console.cloud.google.com, crie um projeto. Em **APIs e serviços > Biblioteca**, ative a **Google Calendar API**.
3. Em **IAM e administrador > Contas de serviço**, crie uma conta (sem papéis). Abra a conta, vá em **Chaves > Adicionar chave > JSON** e baixe o arquivo. Ele é uma senha: não envie a ninguém.
4. No https://calendar.google.com, crie a agenda **Prazos Batista & Costa**. Nas configurações dela, em **Compartilhar**, adicione o e-mail da conta de serviço (campo `client_email` do arquivo) com permissão **Fazer alterações nos eventos**. Compartilhe também com o outro sócio.
5. Ainda nas configurações, em **Integrar agenda**, copie o **ID da agenda**.
6. No `secrets.toml`, acrescente:

       GOOGLE_AGENDA_ID = "o ID copiado"
       GOOGLE_CONTA_SERVICO = '''
       cole aqui o conteúdo inteiro do arquivo JSON
       '''

7. Rode `pip install -r requirements.txt`, reinicie e, em **Calendário de prazos**, clique em **Sincronizar com o Google Agenda**.
8. Para o robô diário, crie no GitHub os secrets `GOOGLE_AGENDA_ID` e `GOOGLE_CONTA_SERVICO` (o conteúdo do JSON, sem aspas).

Com o `GOOGLE_AGENDA_ID` preenchido, o **Calendário de prazos** mostra os botões para adicionar e abrir a agenda. Antes, compartilhe a agenda com o e-mail Google de cada pessoa e **não** marque *Disponibilizar publicamente*: os eventos têm dados de casos.

Ao salvar um prazo ou caso, o envio acontece sozinho. Para receber notificações no celular, cada sócio ativa as notificações dessa agenda no aplicativo Google Agenda.

## Usar no celular
Com o sistema rodando no computador, o terminal mostra o endereço **Network URL** (algo como `http://192.168.0.10:8501`). Abra esse endereço no celular conectado **ao mesmo Wi-Fi**. Use só na rede do escritório ou de casa, nunca em Wi-Fi público. Fora dessa rede é preciso publicar o sistema.

## Publicar
Repositório **privado** no GitHub, app no share.streamlit.io apontando para `app.py`, conteúdo do `secrets.toml` em **Secrets** e compartilhamento restrito aos dois sócios.

## Backup
Defina `SUPABASE_URL` e `SUPABASE_SECRET_KEY` no computador do escritório e rode `python backup.py` toda semana.
A pasta gerada tem dados sigilosos: guarde criptografada.

## Limites conhecidos
- Não há restauração automática do backup.
- Não há aviso por WhatsApp.
- "Manter conectado" guarda um cookie no navegador: não marque em computador de terceiros. Com várias abas abertas, o sistema pode pedir o login de novo. Ainda não foi testado no app publicado.
- CPF/CNPJ com dígito errado é recusado. Para testar, use `111.444.777-35` ou deixe em branco.
- "Visualizou" registra o que é aberto pelo sistema (listas, registros, links de anexo e termos).
- Campo em branco não distingue "pendente" de "não existe".
- "Procedimento confirmado pelo advogado" é só uma marcação; não bloqueia o protocolo.
- Um processo protocolado com pagamento pendente aparece na aba 2 e na aba 5 (o cadastro é um só).
