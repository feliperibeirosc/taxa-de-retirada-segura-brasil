# Como refazer os resultados

1. `python baixar_dados.py`: baixa as séries públicas para `dados/`.
2. `python simulacao.py`: roda as simulações e validações (cerca de 4 minutos) e grava `resultados/`. Com os mesmos dados, o resultado sai idêntico.
3. `python testes/conferir_motor.py`: compara o cálculo com uma segunda implementação. `python testes/conferir_juntar.py`: faz o mesmo com a conta do modo "Juntar dinheiro" (`visual/juntar.js`); precisa de Node.
4. `python montar_simulador.py`: gera `../simulador.html` e `resultados/grade.csv`.
5. `node visual/gerar.mjs`: gera os carrosséis e a imagem que aparece quando o endereço do site é compartilhado (`publicar/site/og.png`). `node visual/gerar.mjs qr`: gera a folha com o QR code e o endereço do site (`../E3-G04-qr-code.pdf`). `node visual/gerar.mjs 4`: gera o vídeo narrado da peça 4 (Edge e ffmpeg). Textos, tempos e efeitos ficam em `visual/roteiros.js`; voz, trilha e efeitos, em `audio/`.
6. Para atualizar o site: copie `../simulador.html` para `publicar/site/index.html`, copie os vídeos e as capas de `../pecas/videos` para `publicar/site/videos` e rode `npx wrangler deploy` na pasta `publicar`. O `videos.js` entrega os vídeos em partes, o que o iPhone exige.

Precisa de Python com numpy e de Node. O visual segue o sistema do projeto Moonphase (fontes Outfit, Inter e Geist Mono).

O código está em https://github.com/feliperibeirosc/taxa-de-retirada-segura-brasil. Não vão para o repositório (ver `../.gitignore`): `dados/anbima_*.xls`, porque a ANBIMA restringe a redistribuição dos índices, e `dados/damodaran.html`, que é uma página de terceiros (o passo 1 baixa os dois); a pasta `audio/`; a cópia do site em `publicar/site`; e a configuração da hospedagem (`publicar/wrangler.jsonc`).
