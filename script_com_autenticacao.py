import requests
import json
import time
import pandas as pd
import base64
from pathlib import Path
from shapely.geometry import Polygon, Point
from collections import defaultdict
from token_autenticacao import SECRET_KEY

# VERSÃO CORRIGIDA - Usando Basic Auth com headers anti-Cloudflare

# CONFIGURE SUAS CREDENCIAIS AQUI
APP_ID = "207"  # ⚠️ Substitua pelo seu App ID
SECRET_KEY = SECRET_KEY  # ⚠️ Substitua pela sua Secret Key

# Gera o token Basic Auth (Base64 de "app_id:secret_key")
credentials = f"{APP_ID}:{SECRET_KEY}"
auth_token = base64.b64encode(credentials.encode()).decode()

# Cria uma sessão persistente (mantém cookies)
session = requests.Session()

headers = {
    "Authorization": f"Basic {auth_token}",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9,pt-BR;q=0.8,pt;q=0.7",
    "Connection": "keep-alive",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
    "sec-ch-ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"'
}

session.headers.update(headers)

# Sessão separada para API pública (sem autenticação)
session_publica = requests.Session()

headers_publicos = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36",
    "Referer": "https://ledger.upland.me/",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Content-Type": "application/json; charset=utf-8",
    "Connection": "keep-alive"
}

session_publica.headers.update(headers_publicos)

BASE_URL = "https://api.prod.upland.me/developers-api"

CIDADES = {
    "Singapore": 120,
    "Los Angeles": 32,
    "San Francisco": 1,
    "Manhattan": 29,
    "Madrid": 117,
    "Sao Paulo": 48,
    "London": 59,
    "Detroit": 73,
    "Washington": 85,
    "Bermuda": 77
}


def buscar_bairros(city_id):
    """Busca todos os bairros de uma cidade via API autenticada"""
    url = f"{BASE_URL}/neighborhoods"
    params = {"cityId": city_id}
    
    try:
        print(f"   🌐 URL: {url}")
        print(f"   📦 Params: {params}")
        
        response = session.get(url, params=params, timeout=30)
        
        print(f"   📊 Status: {response.status_code}")
        print(f"   📝 Content-Type: {response.headers.get('content-type')}")
        print(f"   📄 Primeiros 200 chars: {response.text[:200]}")
        
        if response.status_code == 200:
            if not response.text.strip():
                print(f"   ⚠️ Resposta vazia!")
                return []
            
            data = response.json()
            bairros = data.get("results", [])
            print(f"✓ Encontrados {len(bairros)} bairros")
            return bairros
        else:
            print(f"❌ Erro ao buscar bairros: {response.status_code}")
            print(f"   Resposta completa: {response.text[:1000]}")
            return []
    except json.JSONDecodeError as e:
        print(f"❌ Erro ao decodificar JSON: {e}")
        print(f"   Resposta completa: {response.text[:1000]}")
        return []
    except Exception as e:
        print(f"❌ Exceção ao buscar bairros: {e}")
        return []

def criar_poligono_bairro(bairro):
    """Cria polígono a partir das boundaries do bairro"""
    try:
        boundaries = bairro.get("boundaries", [])
        
        if not boundaries or len(boundaries) == 0:
            return None
        
        coords = boundaries[0] if isinstance(boundaries[0][0], list) else boundaries
        
        if len(coords) < 3:
            return None
        
        poligono = Polygon(coords)
        
        if not poligono.is_valid:
            return None
        
        return poligono
    except Exception as e:
        return None

def buscar_todas_propriedades(city_id):
    """Busca todas as propriedades de uma cidade (com paginação)"""
    url = f"{BASE_URL}/v2/properties"
    
    todas_props = []
    next_token = None
    page = 1
    
    print(f"\n🔍 Buscando propriedades...")
    
    while True:
        params = {
            "cityId": city_id,
            "pageSize": 500
        }
        
        if next_token:
            params["nextPageToken"] = next_token
        
        try:
            response = session.get(url, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                results = data.get("results", [])
                
                if not results:
                    break
                
                todas_props.extend(results)
                print(f"   Página {page}: {len(results)} propriedades ({len(todas_props)} total)")
                
                next_token = data.get("nextPageToken")
                if not next_token:
                    break
                
                page += 1
                time.sleep(0.5)
            else:
                print(f"   ❌ Erro na página {page}: {response.status_code}")
                print(f"   Resposta: {response.text[:200]}")
                break
        except Exception as e:
            print(f"   ❌ Exceção na página {page}: {e}")
            break
    
    return todas_props

def identificar_bairro_correto(prop, bairros_map):
    """Identifica o bairro correto de uma propriedade"""
    neighborhood_id = prop.get("neighborhood", {}).get("id")
    
    if neighborhood_id and neighborhood_id in bairros_map:
        return bairros_map[neighborhood_id]["name"]
    
    lat = prop.get("latitude")
    lon = prop.get("longitude")
    
    if lat and lon:
        ponto = Point(lon, lat)
        
        for bairro_id, bairro_data in bairros_map.items():
            poligono = bairro_data.get("polygon")
            if poligono and poligono.contains(ponto):
                return bairro_data["name"]
    
    return "Desconhecido"

def buscar_cidade_completa(city_id, nome_cidade):
    """Busca TODAS as propriedades de uma cidade via API autenticada"""
    print(f"\n🏙️  Buscando propriedades de {nome_cidade} (ID: {city_id})")
    print("="*80)
    
    bairros = buscar_bairros(city_id)
    
    if not bairros:
        print("❌ Não foi possível carregar os bairros")
        return None
    
    bairros_map = {}
    for bairro in bairros:
        bairro_id = bairro.get("id")
        poligono = criar_poligono_bairro(bairro)
        
        bairros_map[bairro_id] = {
            "name": bairro.get("name"),
            "polygon": poligono
        }
    
    props = buscar_todas_propriedades(city_id)
    
    if not props:
        print("\n❌ Nenhuma propriedade encontrada")
        return None
    
    print(f"\n✅ Total de propriedades coletadas: {len(props)}")
    
    print(f"\n🏘️  Identificando bairros das propriedades...")
    
    for prop in props:
        neighborhood_info = prop.get("neighborhood", {})
        
        if neighborhood_info and neighborhood_info.get("name"):
            prop["neighborhood_name"] = neighborhood_info.get("name")
        else:
            prop["neighborhood_name"] = identificar_bairro_correto(prop, bairros_map)
    
    return props

def analisar_propriedades(props):
    """Analisa e categoriza propriedades"""
    stats = {
        "total": len(props),
        "owned": 0,
        "for_sale": 0,
        "locked": 0,
        "por_bairro": defaultdict(int)
    }
    
    for prop in props:
        status = prop.get("status", "").lower()
        
        if status == "owned":
            stats["owned"] += 1
        elif status == "for sale":
            stats["for_sale"] += 1
        elif status == "locked":
            stats["locked"] += 1
        
        bairro = prop.get("neighborhood_name", "Desconhecido")
        stats["por_bairro"][bairro] += 1
    
    return stats

def buscar_area_propriedade(prop_id):
    """Busca a área de uma propriedade na API pública"""
    url = f"https://api.prod.upland.me/api/properties/{prop_id}"
    
    try:
        # Primeiro tenta com a sessão pública (sem autenticação)
        response = session_publica.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            area = data.get("area") or data.get("size") or data.get("prop2dSize")
            return area
        
        # Se não funcionar, tenta com a sessão autenticada como fallback
        response2 = session.get(url, timeout=10)
        
        if response2.status_code == 200:
            data = response2.json()
            area = data.get("area") or data.get("size") or data.get("prop2dSize")
            return area
            
        return None
    except Exception as e:
        return None

def calcular_mint_por_area_bairros(props, bairros_list):
    """Calcula mint/área para cada bairro usando uma amostra"""
    print(f"\n💰 Calculando relação Mint/Área por bairro...")
    print(f"   (Consultando 1 propriedade por bairro na API pública)")
    
    props_por_bairro = defaultdict(list)
    for prop in props:
        bairro = prop.get("neighborhood_name", "Desconhecido")
        props_por_bairro[bairro].append(prop)
    
    resultados = {}
    
    for i, bairro in enumerate(bairros_list, 1):
        bairro_nome = bairro[0]
        props_bairro = props_por_bairro.get(bairro_nome, [])
        
        if not props_bairro:
            resultados[bairro_nome] = {
                "mint_price": None,
                "area": None,
                "mint_per_area": None
            }
            continue
        
        prop_amostra = props_bairro[0]
        prop_id = prop_amostra.get("id")
        mint_price = prop_amostra.get("mintPrice")
        
        if not prop_id or not mint_price:
            resultados[bairro_nome] = {
                "mint_price": None,
                "area": None,
                "mint_per_area": None
            }
            continue
        
        area = buscar_area_propriedade(prop_id)
        
        if area and area > 0:
            mint_per_area = mint_price / area
            resultados[bairro_nome] = {
                "mint_price": mint_price,
                "area": area,
                "mint_per_area": mint_per_area
            }
            print(f"   [{i}/{len(bairros_list)}] {bairro_nome:35} → {mint_per_area:>10,.2f} UPX/m²")
        else:
            resultados[bairro_nome] = {
                "mint_price": mint_price,
                "area": None,
                "mint_per_area": None
            }
            print(f"   [{i}/{len(bairros_list)}] {bairro_nome:35} → Área não disponível")
        
        time.sleep(0.2)
    
    return resultados

def salvar_resultados(props, nome_cidade, stats):
    """Salva resultados em JSON e Excel"""
    
    print(f"\n📊 Estatísticas de {nome_cidade}:")
    print(f"   Total: {stats['total']:,} propriedades")
    print(f"   Owned: {stats['owned']:,}")
    print(f"   À venda: {stats['for_sale']:,}")
    print(f"   Locked: {stats['locked']:,}")
    
    todos_bairros = sorted(stats['por_bairro'].items(), key=lambda x: x[1], reverse=True)
    print(f"\n🏘️  Propriedades por bairro (total: {len(todos_bairros)} bairros):")
    for i, (bairro, qtd) in enumerate(todos_bairros, 1):
        print(f"   {i:2}. {bairro:35} → {qtd:>6,} propriedades")
    
    mint_por_area = calcular_mint_por_area_bairros(props, todos_bairros)
    
    # Pasta de saída sempre relativa ao próprio script (independente de onde é executado)
    # script: bot-upland/automacoes_adicionais/nao_mintadas/script_com_autenticacao.py
    # pasta:  bot-upland/relatorio_nao_mintadas/  (dois níveis acima)
    script_dir = Path(__file__).parent
    pasta_saida = script_dir.parent.parent / "relatorio_nao_mintadas"
    pasta_saida.mkdir(exist_ok=True)

    nome_arquivo = nome_cidade.lower().replace(' ', '_')
    filename_json  = pasta_saida / f"relatorio_propriedades_{nome_arquivo}.json"
    filename_excel = pasta_saida / f"relatorio_propriedades_{nome_arquivo}.xlsx"

    with open(filename_json, "w", encoding="utf-8") as f:
        json.dump(props, f, ensure_ascii=False, indent=2)
    print(f"\n💾 JSON salvo: {filename_json}")
    
    
    with pd.ExcelWriter(str(filename_excel), engine='openpyxl') as writer:
        df_props = []
        for prop in props:
            df_props.append({
                "ID da propriedade": prop.get("id"),
                "Endereço": prop.get("address"),
                "Status": prop.get("status"),
                "Bairro": prop.get("neighborhood_name"),
                "Preço do mint": prop.get("mintPrice"),
                "Cidade": prop.get("city", {}).get("name")
            })
        
        df = pd.DataFrame(df_props)
        df.to_excel(writer, sheet_name='Propriedades', index=False)
        
        worksheet = writer.sheets['Propriedades']
        for row in range(2, len(df) + 2):
            cell = worksheet.cell(row=row, column=1)
            if cell.value:
                cell.number_format = '0'
        
        df_bairros_data = []
        for i, (bairro, qtd) in enumerate(todos_bairros, 1):
            dados_bairro = mint_por_area.get(bairro, {})
            df_bairros_data.append({
                "#": i,
                "Bairro": bairro,
                "Quantidade": qtd,
                "Mint Price (amostra)": dados_bairro.get("mint_price"),
                "Área up² (amostra)": dados_bairro.get("area"),
                "Mint/Área (UPX/up²)": dados_bairro.get("mint_per_area")
            })
        
        df_bairros = pd.DataFrame(df_bairros_data)
        df_bairros.to_excel(writer, sheet_name='Por Bairro', index=False)
        
        worksheet_bairros = writer.sheets['Por Bairro']
        for row in range(2, len(df_bairros) + 2):
            cell_qtd = worksheet_bairros.cell(row=row, column=3)
            if cell_qtd.value:
                cell_qtd.number_format = '#,##0'
            
            cell_mint = worksheet_bairros.cell(row=row, column=4)
            if cell_mint.value:
                cell_mint.number_format = '#,##0'
            
            cell_area = worksheet_bairros.cell(row=row, column=5)
            if cell_area.value:
                cell_area.number_format = '#,##0.00'
            
            cell_ratio = worksheet_bairros.cell(row=row, column=6)
            if cell_ratio.value:
                cell_ratio.number_format = '#,##0.00'
        
        print(f"\n🛣️  Contando propriedades por rua...")
        ruas_count = defaultdict(int)

        for prop in props:
            endereco = prop.get("address")
            
            # Pula se endereço for None ou vazio
            if not endereco:
                continue
            
            endereco = endereco.strip()
            
            if not endereco:
                continue
            
            # Remove o bairro (após vírgula)
            if ',' in endereco:
                # Pega tudo antes da primeira vírgula
                endereco_sem_bairro = endereco.split(',')[0].strip()
            else:
                endereco_sem_bairro = endereco
            
            # Extrai o nome da rua (remove número/sufixos)
            partes = endereco_sem_bairro.split()
            
            if len(partes) == 0:
                continue
            
            # --- LÓGICA DE EXTRAÇÃO POR PADRÃO ---
            
            # Padrão 1: Número no início (EUA, Brasil, etc)
            # "123 MAIN ST" -> "MAIN ST"
            # "10-10 ROCKAWAY BLVD" -> "ROCKAWAY BLVD"
            primeira_parte = partes[0].replace('-', '').replace('/', '').replace('.', '')
            
            if primeira_parte.isdigit() and len(partes) > 1:
                rua = ' '.join(partes[1:])
            
            # Padrão 2: Japonês - formato "2-CHOME-10-13 KONAN"
            # Remove tudo antes do último número-hífen
            elif '-CHOME-' in endereco_sem_bairro.upper():
                # Encontra onde termina a numeração japonesa
                for i, parte in enumerate(partes):
                    if '-' not in parte or not any(c.isdigit() for c in parte):
                        rua = ' '.join(partes[i:])
                        break
                else:
                    rua = endereco_sem_bairro
            
            # Padrão 3: Nome no início (alguns endereços dos EUA)
            # "BEACH 148 STREET" -> "BEACH STREET"
            else:
                # Remove números do meio/final
                partes_limpas = []
                for parte in partes:
                    # Remove partes que são apenas números ou números com sufixos (148, 10-10, 247B)
                    parte_limpa = parte.replace('-', '').replace('/', '')
                    
                    # Se não for só número/letra-número, mantém
                    if not (parte_limpa.isdigit() or 
                            (len(parte_limpa) > 1 and parte_limpa[:-1].isdigit())):
                        partes_limpas.append(parte)
                
                rua = ' '.join(partes_limpas) if partes_limpas else endereco_sem_bairro
            
            # Remove sufixos numéricos finais se existirem
            rua_partes = rua.split()
            if len(rua_partes) > 1:
                ultima_parte = rua_partes[-1].replace('-', '').replace('/', '')
                if ultima_parte.isdigit():
                    rua = ' '.join(rua_partes[:-1])
            
            # Adiciona à contagem
            if rua and rua.strip():
                ruas_count[rua.strip()] += 1


        
        ruas_ordenadas = sorted(ruas_count.items(), key=lambda x: x[1], reverse=True)
        
        df_ruas = pd.DataFrame([
            {"#": i, "Rua": rua, "Quantidade": qtd}
            for i, (rua, qtd) in enumerate(ruas_ordenadas, 1)
        ])
        df_ruas.to_excel(writer, sheet_name='Por Rua', index=False)
        
        worksheet_ruas = writer.sheets['Por Rua']
        for row in range(2, len(df_ruas) + 2):
            cell = worksheet_ruas.cell(row=row, column=3)
            if cell.value:
                cell.number_format = '#,##0'
        
        print(f"   ✓ Encontradas {len(ruas_ordenadas)} ruas diferentes")
        
        df_resumo = pd.DataFrame([
            {"Métrica": "Total de propriedades", "Valor": stats['total']},
            {"Métrica": "Propriedades Owned", "Valor": stats['owned']},
            {"Métrica": "Propriedades à venda", "Valor": stats['for_sale']},
            {"Métrica": "Propriedades locked", "Valor": stats['locked']},
            {"Métrica": "", "Valor": ""},
            {"Métrica": "Total de bairros", "Valor": len(todos_bairros)},
            {"Métrica": "Total de ruas", "Valor": len(ruas_ordenadas)},
            {"Métrica": "", "Valor": ""},
            {"Métrica": "Bairro com maior número de propriedades", "Valor": todos_bairros[0][0] if todos_bairros else "N/A"},
            {"Métrica": "Quantidade de propriedades", "Valor": todos_bairros[0][1] if todos_bairros else 0},
        ])
        df_resumo.to_excel(writer, sheet_name='Resumo', index=False)
    
    print(f"\n💾 Excel salvo: {filename_excel}")
    print(f"   📑 Abas criadas:")
    print(f"      1. Propriedades (todas as {len(df):,} propriedades)")
    print(f"      2. Por Bairro ({len(todos_bairros)} bairros + Mint/Área)")
    print(f"      3. Por Rua ({len(ruas_ordenadas)} ruas)")
    print(f"      4. Resumo (estatísticas gerais)")

def main():
    print("🏘️  BUSCAR TODAS AS PROPRIEDADES - API AUTENTICADA")
    print("   Usando Basic Auth (App ID + Secret Key)\n")
    
    if SECRET_KEY == "sua_secret_key_aqui":
        print("❌ ERRO: Configure suas credenciais!")
        print("   Edite as linhas 9-10 do script:")
        print("   APP_ID = 'seu_app_id'")
        print("   SECRET_KEY = 'sua_secret_key'")
        return
    
    print(f"🔑 App ID: {APP_ID}")
    print(f"🔑 Auth Token: Basic {auth_token[:20]}...\n")
    
    print("Cidades disponíveis:")
    for nome, city_id in CIDADES.items():
        print(f"  {nome:20} (ID: {city_id})")

    city_id_input = input("\nDigite o ID da cidade: ").strip()

    try:
        city_id = int(city_id_input)
        
        # Busca o nome da cidade pelo ID
        nome_cidade = None
        for nome, cid in CIDADES.items():
            if cid == city_id:
                nome_cidade = nome
                break
        
        if not nome_cidade:
            nome_cidade = f"Cidade_{city_id}"
        
    except ValueError:
        print("❌ ID inválido. Digite apenas números.")
        return

    start = time.time()
    props = buscar_cidade_completa(city_id, nome_cidade)

    if not props:
        print("\n❌ Nenhuma propriedade coletada")
        return
    


    stats = analisar_propriedades(props)
    salvar_resultados(props, nome_cidade, stats)
    
    print(f"\n⏱️  Tempo total: {round(time.time() - start, 1)}s")
    print("\n✅ Processo concluído!")
    print("\n💡 VANTAGENS DA API AUTENTICADA:")
    print("   ✓ Dados completos e confiáveis")
    print("   ✓ Paginação automática (500 props/página)")
    print("   ✓ Informações de bairro já incluídas")
    print("   ✓ Mint prices e status atualizados")
    print("   ✓ Cálculo Mint/Área por bairro")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrompido pelo usuário")
    except Exception as e:
        print(f"\n❌ Erro: {e}")
        import traceback
        traceback.print_exc()