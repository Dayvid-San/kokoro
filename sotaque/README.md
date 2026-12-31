# sotaque: sotaque e cadencia sobre o Kokoro (experimento)

Sem LLM: regras de fonemas + medidas tiradas de uma gravacao.

## Instalar (Python 3.10 a 3.12, com ffmpeg)

    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -e .
    pip install -r sotaque/requirements.txt

Os pesos sao baixados do Hugging Face na primeira execucao.
Rode os comandos na raiz do repositorio.

## Usar

So o sotaque:

    python -m sotaque --texto "Abri a porta." --sotaque sergipano

Copiar a cadencia de uma gravacao (o texto precisa ser o que foi falado):

    python -m sotaque --texto "Abri a porta." --audio minha.m4a

Guardar o jeito de falar e usar em outra frase:

    python -m sotaque --texto "Abri a porta." --audio minha.m4a --salvar-perfil eu.json
    python -m sotaque --texto "Outra frase qualquer." --perfil eu.json

Se o audio tiver a frase repetida, escolha uma com --trecho 0.8-6.9.

## Criar um sotaque

Copie uma pasta de `sotaque/perfis/` e edite o `regras.json`. Cada regra e um par
[expressao regular, substituicao] aplicado aos fonemas do eSpeak, em ordem.

## Limites atuais

- Alinhamento (DTW): em teste com audio sintetico de duracoes conhecidas, erro mediano
  de 0 a 25 ms. Com gravacao humana o custo e bem maior (0,79 contra 0,08 a 0,26) e o
  erro real nao foi medido.
- A energia (intensidade) ainda nao e copiada; o timbre nao e clonado.
- O perfil resume a cadencia em cinco numeros: e uma aproximacao grosseira.
- Os sotaques alem do sergipano nao foram validados por falantes.
- O perfil e derivado da sua voz: pense antes de publicar o .json.
