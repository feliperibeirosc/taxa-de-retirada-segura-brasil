# Taxa de retirada segura no Brasil

Nos Estados Unidos, a dica é tirar 4% das economias no primeiro ano da aposentadoria e, depois, só acompanhar a inflação. Este projeto calcula qual é esse número no Brasil, com dados brasileiros, e mostra o resultado em um simulador gratuito.

**Simulador:** https://aposentadoria.moonphase.com.br

Aqui estão o código das contas, os dados públicos usados, os resultados e a página do simulador. Qualquer pessoa pode refazer tudo.

## Resultado principal

É quanto tirar no primeiro ano para o dinheiro durar em pelo menos 95 de cada 100 simulações, com tudo na renda fixa (Selic) e já com impostos e custos.

| Prazo | Juros 2 pontos menores | Juros como a média de 1994 a 2026 | Alerta: juros 4 pontos menores |
|---|---|---|---|
| 30 anos | 4,4% | 5,5% | 3,4% |
| 40 anos | 3,8% | 5,0% | 2,8% |
| 50 anos | 3,5% | 4,8% | 2,4% |

Com dinheiro na bolsa, o número cai. O simulador mostra todas as combinações.

## Modo "Juntar dinheiro"

O simulador também responde à pergunta de quem está começando: quanto guardar por mês para parar de trabalhar em certa idade e tirar um valor por mês até os 90 anos? A conta (`codigo/visual/juntar.js`) roda no navegador e simula a vida inteira em 5 mil trajetórias, com os mesmos dados e o mesmo tipo de sorteio.

- O resultado principal usa juros 2 pontos abaixo da média de 1994 a 2026, por cautela, porque o prazo é longo. Os outros dois cenários também aparecem.
- O valor guardado e o valor tirado acompanham a inflação. O imposto incide sobre todo o ganho acumulado, na hora de tirar.
- Simplificação: com bolsa e renda fixa juntas, a divisão é refeita todo mês, sem imposto. No modo "Usar o que juntei", ela é refeita uma vez por ano, com imposto. Com as mesmas trajetórias, por 30 anos, isso melhora o resultado em cerca de 1 pessoa em 100 perto do limite do teste e em até 4 nos planos mais arriscados.

## Como a conta é feita

- **Dados:** 388 meses, de julho de 1994 a outubro de 2026, de inflação (IPCA), renda fixa (Selic) e bolsa (Ibovespa).
- **Simulação:** o computador sorteia blocos de meses seguidos (12 meses, em média) e monta 10 mil trajetórias por cenário. Bolsa, juros e inflação do mesmo mês andam juntos. O nome técnico é bootstrap estacionário (Politis e Romano, 1994).
- **Saque:** valor fixo, corrigido pela inflação, ou uma regra flexível simplificada de Guyton e Klinger (2006).
- **Impostos e custos:** 15% sobre o ganho nominal e 0,5% ao ano, de forma simplificada.
- **Cenários:** cinco carteiras (0%, 25%, 50%, 75% e 100% em ações), três prazos (30, 40 e 50 anos) e taxas de 2% a 8% ao ano, de 0,1 em 0,1 ponto.

## Como refazer

Precisa de Python com numpy. Para os carrosséis e os vídeos, também de Node, Edge e ffmpeg.

```
cd codigo
python baixar_dados.py            # baixa as séries públicas
python simulacao.py               # cerca de 4 minutos; grava resultados/
python testes/conferir_motor.py   # compara com uma segunda implementação
python testes/conferir_juntar.py   # o mesmo, para o modo "Juntar dinheiro" (precisa de Node)
python montar_simulador.py        # gera ../simulador.html
```

Com os mesmos dados, o `resultados/resultados.json` sai idêntico ao que está aqui. Os detalhes estão em [codigo/LEIA-ME.md](codigo/LEIA-ME.md).

## Como o código foi conferido

- Com rendimento zero, a taxa de 3,3% dura 30 anos e a de 3,4% não, como manda a conta (1/30).
- Com dados dos Estados Unidos de 1928 a 1995, com metade em ações e metade em títulos, a taxa de 4% durou em 37 de 39 períodos de 30 anos (94,9%), perto dos 95% de Cooley, Hubbard e Walz (1998).
- Uma segunda implementação, escrita de outra forma, deu os mesmos meses de falha em 960 trajetórias.
- No modo "Juntar dinheiro", uma segunda implementação deu o mesmo número de sucessos em oito planos, com 5 mil trajetórias cada.

## O que tem em cada pasta

| Caminho | Conteúdo |
|---|---|
| `simulador.html` | O simulador pronto, em um arquivo só. Abre sem internet |
| `codigo/simulacao.py` | Base de dados, simulações e validações |
| `codigo/montar_simulador.py` | Junta o modelo da página e a grade de resultados |
| `codigo/testes/` | As segundas implementações, usadas na conferência |
| `codigo/dados/` | Séries públicas, baixadas em 6 de dezembro de 2026 |
| `codigo/resultados/` | Resultados completos (`resultados.json`), a grade do simulador (`grade.csv`) e a base mensal |
| `codigo/visual/` | Modelo da página do simulador e gerador dos carrosséis e vídeos |
| `codigo/publicar/videos.js` | Entrega os vídeos em partes na hospedagem, o que o iPhone exige |

## De onde vêm os dados

- Banco Central do Brasil, Sistema Gerenciador de Séries Temporais: IPCA (série 433) e Selic (série 4390).
- Ipeadata: Ibovespa, fechamento diário (série GM366_IBVSP366).
- Federal Reserve Bank of St. Louis (FRED): CPI (CPIAUCNS) e Fed Funds (FEDFUNDS).
- ANBIMA: IRF-M e IMA-B, usados só em uma análise complementar.
- Aswath Damodaran (NYU Stern): retornos anuais nos Estados Unidos, usados só na validação e na comparação entre Brasil e Estados Unidos.

## O que não está aqui

- Os arquivos da ANBIMA e a página de Damodaran, que são de terceiros. O `baixar_dados.py` busca os dois.
- A voz, a trilha e os efeitos dos vídeos, gerados no ElevenLabs, e as peças prontas. Os vídeos estão na página do simulador.
- A configuração da hospedagem.

## Licença

O código está sob a licença MIT (arquivo `LICENSE`). Os dados pertencem às fontes citadas. As fontes Outfit, Inter e Geist Mono, em `codigo/visual/`, são distribuídas pelos seus autores sob a SIL Open Font License 1.1.

## Aviso

Material educativo. Não é recomendação de investimento, e o resultado não é garantia: é um teste com dados do passado.

Grupo G04, disciplina Projeto Dirigido, Universidade Federal do ABC (UFABC), 2026.
