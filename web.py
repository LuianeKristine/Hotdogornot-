from flask import Flask, render_template, request, jsonify
import io
from PIL import Image
import numpy as np

app = Flask(__name__)

def query(file_bytes):
    """
    Detector de hot dog otimizado
    """
    try:
        image = Image.open(io.BytesIO(file_bytes))
        
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Redimensionar para análise
        img_small = image.copy()
        img_small.thumbnail((150, 150))
        pixels = np.array(img_small)
        
        h, w, _ = pixels.shape
        total = h * w
        
        # Contadores
        bread_pixels = 0    # Pão: tons bege/dourado
        meat_pixels = 0     # Salsicha: marrom/rosa/vermelho
        red_pixels = 0      # Ketchup
        yellow_pixels = 0   # Mostarda
        
        for y in range(h):
            for x in range(w):
                r, g, b = pixels[y, x]
                
                # PÃO: bege/dourado (expandido)
                # Pão de hot dog: tons de bege, dourado, marrom claro
                if (180 < r < 250 and 140 < g < 225 and 60 < b < 160 and b < g):
                    bread_pixels += 1
                
                # SALSICHA: marrom-avermelhado, NÃO rosa de pele
                # Salsicha: RGB(120-190, 60-120, 40-100)
                # R deve ser maior que G, e G maior que B
                elif 115 < r < 200 and 55 < g < 130 and 35 < b < 110:
                    # Verificar que não é pele (pele tem R, G e B mais equilibrados)
                    if r > g + 10 and g > b + 10:
                        meat_pixels += 1
                
                # KETCHUP: vermelho intenso
                if r > 150 and g < 85 and b < 85 and r > g + 70:
                    red_pixels += 1
                
                # MOSTARDA: amarelo mostarda forte
                if r > 200 and 175 < g < 255 and b < 90:
                    yellow_pixels += 1
        
        # Calcular percentuais
        bread_pct = (bread_pixels / total) * 100
        meat_pct = (meat_pixels / total) * 100
        condiment_pct = ((red_pixels + yellow_pixels) / total) * 100
        
        print(f"[ANÁLISE] Pão: {bread_pct:.1f}% | Salsicha: {meat_pct:.1f}% | Condimentos: {condiment_pct:.1f}%")
        
        # CRITÉRIOS DE DETECÇÃO AJUSTADOS:
        # Hot dog pode ter pouco pão visível (às vezes a foto foca na salsicha)
        has_bread = bread_pct > 3           # Pelo menos 3% de pão
        has_meat = meat_pct > 8             # Pelo menos 8% de salsicha
        has_condiments = condiment_pct > 5  # Ketchup/mostarda é forte indicador
        
        # Rejeitar se for muito uniforme
        too_uniform = (bread_pct > 60) or (meat_pct > 50)
        
        # Score de confiança
        score = 0
        
        if has_bread:
            score += 35
        if has_meat:
            score += 50
        if has_condiments:
            score += 25  # Condimentos são forte indicador!
        
        # Bonus se proporções parecem hot dog
        if bread_pct > 5 and meat_pct > 10:
            score += 20
        
        # Super bonus se tem salsicha + condimentos (muito característico)
        if meat_pct > 10 and condiment_pct > 5:
            score += 15
        
        # Penalidade se muito uniforme
        if too_uniform:
            score -= 40
        
        # DECISÃO FINAL - threshold mais baixo
        is_hotdog = (has_meat and not too_uniform) and score >= 75
        
        confidence = min(score, 95)
        
        print(f"[RESULTADO] É hot dog: {is_hotdog} | Score: {score} | Confiança: {confidence}%")
        
        if is_hotdog:
            return {
                "is_hotdog": True,
                "confidence": f"{confidence}%",
                "message": "É HOTDOG"
            }
        else:
            return {
                "is_hotdog": False,
                "confidence": f"{max(70, 100 - confidence)}%",
                "message": "NÃO É HOTDOG"
            }
            
    except Exception as e:
        print(f"[ERRO] {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            "is_hotdog": False,
            "confidence": "0%",
            "message": "NÃO É HOTDOG"
        }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload():
    if 'file1' not in request.files:
        return jsonify({"error": "Nenhum arquivo enviado"}), 400
    
    file = request.files['file1']
    
    if file.filename == '':
        return jsonify({"error": "Nenhum arquivo selecionado"}), 400
    
    file_bytes = file.read()
    modeldata = query(file_bytes)
    return jsonify(modeldata)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=81, debug=True)