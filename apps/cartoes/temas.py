"""Textos e arquivos de cada tema de cartão. Para criar outro, acrescente aqui e em static/<pasta>/."""
from django.utils import timezone

TEMAS = {
    "natal": {
        "id": "natal", "rotulo": "Natal", "titulo": "um cartão de Natal para você", "cor": "#3a0a24",
        "video": "natal/natal-2027.mp4", "video_rotulo": "Natal e Ano Novo da ApSoft (24 s)", "capa": "natal/capa.jpg", "link": "natal/link.jpg",
        "abertura": "tem um presente para você", "botao": "Abrir presente", "saudacao": "Feliz Natal,",
        "falas": [[0.7, 5.2, "Um presente para", ""], [9, 13.4, "Feliz Natal,", "!"], [15.6, 23.4, "E um feliz 2027,", "!"]],
        "jogo": "Da ceia à virada", "jogo_texto": "Dois minijogos em um minuto: encha o saco de presentes e depois solte os fogos.",
        "regras": [["Natal", "arraste o saco e pegue presentes e estrelas. Fuja do carvão."],
                   ["Ano Novo", "toque nos foguetes. Quanto mais alto, mais pontos."]],
        "desafio": "Fiz {pontos} pontos no jogo de Natal! Consegue passar? Feliz 2027! 🎆 (cartão da apsoft.dev.br)",
        "visitante": "{nome}, que o seu Natal seja leve, com gente querida por perto, e que 2027 chegue com saúde e bons motivos para comemorar.",
        "convite_visitante": "🎄 {nome}, fiz um cartão de Natal para você! Tem um vídeo, uma mensagem e um jogo. Abra aqui:",
        "convite": "🎄 {nome}, preparei um cartão de Natal para você! Tem um vídeo, uma mensagem e um jogo. Abra aqui:",
        "modelos": {
            "amigo": "{nome}, que o seu Natal seja leve, com abraço apertado e gente querida por perto.\n\nE que 2027 chegue com saúde, bons motivos para comemorar e tempo para a gente se encontrar mais.",
            "familia": "{nome}, ter você na minha vida já é presente o ano inteiro.\n\nQue a nossa mesa esteja sempre cheia, de comida e de gente. Feliz Natal e um 2027 de muita saúde para todos nós.",
            "cliente": "{nome}, obrigado pela confiança em 2026.\n\nDesejo a você e à sua equipe um Natal de descanso e alegria, e um 2027 de portas abertas e bons projetos. Conte com a gente.",
        },
    },
    "ano": {
        "id": "ano", "rotulo": "Ano Novo", "titulo": "um cartão de Ano Novo para você", "cor": "#0a0f2c",
        "video": "ano-novo/ano-novo-2027.mp4", "video_rotulo": "Virada na cidade da ApSoft (24 s)", "capa": "ano-novo/capa.jpg", "link": "ano-novo/link.jpg",
        "abertura": "2027 está quase aí", "botao": "Começar a contagem", "saudacao": "Feliz 2027,",
        "falas": [[0.7, 3.5, "Vem contar comigo,", "!"], [10.3, 16, "Feliz Ano Novo,", "!"], [17, 23.4, "2027 é todo seu,", "!"]],
        "jogo": "Sete ondas e fogos", "jogo_texto": "Dois minijogos em um minuto: pule as sete ondas da sorte e depois estoure os fogos.",
        "regras": [["Sete ondas", "toque na tela para pular cada onda e pegar as estrelas."],
                   ["Fogos", "toque nos foguetes. Quanto mais alto, mais pontos."]],
        "desafio": "Pulei as sete ondas e fiz {pontos} pontos! Consegue passar? Feliz 2027! 🎆 (cartão da apsoft.dev.br)",
        "visitante": "{nome}, que 2027 chegue com saúde, paz e muitos motivos para comemorar. Feliz Ano Novo!",
        "convite_visitante": "🎆 {nome}, fiz um cartão de Ano Novo para você! Tem um vídeo, uma mensagem e um jogo. Abra aqui:",
        "convite": "🎆 {nome}, preparei um cartão de Ano Novo para você! Tem um vídeo, uma mensagem e um jogo. Abra aqui:",
        "modelos": {
            "amigo": "{nome}, obrigado por ter feito parte do meu 2026.\n\nQue 2027 venha com saúde, boas histórias e mais tempo para a gente se encontrar. Feliz Ano Novo!",
            "familia": "{nome}, mais um ano que termina com você do meu lado, e é isso que importa.\n\nQue 2027 traga saúde, união e muita alegria para a nossa família. Feliz Ano Novo!",
            "cliente": "{nome}, obrigado pela parceria em 2026.\n\nDesejo a você e à sua equipe um 2027 de saúde, crescimento e bons projetos. Conte com a gente no ano que começa. Feliz Ano Novo!",
        },
    },
}


def tema_da_epoca():
    """Depois do Natal (26/12) até o fim de janeiro o padrão é Ano Novo."""
    d = timezone.localdate()
    return "ano" if d.month == 1 or (d.month == 12 and d.day >= 26) else "natal"


def para_js(tema):
    return {k: tema[k] for k in ("id", "falas", "desafio")}
