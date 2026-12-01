# Entre Circuitos e Sentimentos — versão web para dois celulares

**No dia da feira, a experiência usa apenas dois celulares.** O aplicativo web hospedado na nuvem faz o processamento; não é preciso levar notebook. Um computador é útil para configurar e publicar o projeto antes da feira.

## O que esta versão faz
- Duas personagens (Aurora e Ícaro) geradas pela Gemini API.
- Conversa automática com turnos alternados.
- Intervenções digitadas ou ditadas pelo visitante em qualquer celular.
- Memória de diálogos e intervenções persistida em `data/state.json`.
- Voz sintetizada pelo navegador de cada telefone (Text-to-Speech).
- Reconhecimento de voz no navegador, quando suportado.
- Página de controle para iniciar, parar e reiniciar a história.

## Limitações e requisitos
- É necessário internet e uma chave da Gemini API.
- O servidor fica hospedado na nuvem; os dois telefones acessam o mesmo endereço.
- O reconhecimento de voz depende do navegador (Chrome Android costuma oferecer suporte, mas teste).
- Esta versão é um protótipo: quando uma intervenção chega, ela entra na fila e é tratada no turno seguinte. Não é uma interrupção instantânea do áudio já em reprodução.
- Para preservar os dados, configure armazenamento persistente na hospedagem. Caso contrário, o arquivo JSON pode ser perdido em reinicializações ou deploys.
- A chave da API fica no servidor, não no celular.
- Use um só telefone como microfone de intervenção por vez, se houver eco.

## 1. Criar uma chave Gemini
1. Acesse Google AI Studio: https://aistudio.google.com/app/apikey
2. Crie uma chave de API.
3. Não a publique nem a compartilhe.

## 2. Publicar na nuvem (Render)
1. Crie uma conta no GitHub e no Render.
2. Envie este projeto para um repositório GitHub privado.
3. No Render, escolha **New > Web Service** e conecte o repositório.
4. Build command: `pip install -r requirements.txt`
5. Start command: `gunicorn app:app`
6. Configure as variáveis de ambiente:
   - `GEMINI_API_KEY` = sua chave
   - `GEMINI_MODEL` = `gemini-3.5-flash-lite` (se disponível para sua conta; ajuste conforme a lista atual de modelos)
   - `DATA_DIR` = `/var/data`
7. Se a plataforma/planos oferecerem disco persistente, monte-o em `/var/data`. O arquivo da memória fica em `state.json`.
8. Publique o serviço e espere o endereço HTTPS.

> Render pode oferecer planos, limites e comportamento de suspensão que mudam. Verifique as opções atuais antes da feira. Para uso contínuo em evento, escolha um serviço que não suspenda a aplicação e que ofereça disco persistente.

## 3. Preparar os celulares
1. Conecte ambos os celulares à internet.
2. Abra o endereço HTTPS publicado no celular 1 e acrescente `/aurora`.
3. Abra o mesmo endereço no celular 2 e acrescente `/icaro`.
4. Permita uso de áudio/microfone quando solicitado.
5. Teste a voz nos dois aparelhos. Se possível, use volume moderado e distancie os celulares para reduzir realimentação acústica.

## 4. Iniciar
1. Abra a página raiz do serviço (`https://seu-servico/`) em um navegador ou em um celular.
2. Pressione **Iniciar conversa**.
3. Aurora inicia; Ícaro responde; os turnos alternam.
4. Visitantes podem usar o botão de microfone ou a caixa de texto em qualquer um dos celulares.
5. Para terminar, use **Parar**. Para começar uma história nova, use **Reiniciar história**.

## 5. Teste antes da feira
- Faça 10 minutos de conversa.
- Teste intervenção: “Aurora, ouvi dizer que Ícaro estava flertando com outra IA.”
- Teste pergunta: “Vocês realmente se amam?”
- Teste reconciliação.
- Teste com Wi-Fi congestionado.
- Monitore uso/custos da API.

## Arquivos
- `app.py`: servidor e orquestração.
- `personagens/`: prompts dos personagens.
- `templates/`: páginas de controle e dos celulares.
- `static/style.css`: visual.
- `data/`: memória JSON (criada durante execução).
