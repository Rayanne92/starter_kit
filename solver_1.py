import json
import sys
import datetime
import math
from itertools import combinations, product
from score_function import getSolutionScore


# Définition des types d'antennes
ANTENNA_TYPES = {
    'Nano': {'range': 50, 'capacity': 200, 'cost_on_building': 5_000, 'cost_off_building': 6_000},
    'Spot': {'range': 100, 'capacity': 800, 'cost_on_building': 15_000, 'cost_off_building': 20_000},
    'Density': {'range': 150, 'capacity': 5_000, 'cost_on_building': 30_000, 'cost_off_building': 50_000},
    'MaxRange': {'range': 400, 'capacity': 3_500, 'cost_on_building': 40_000, 'cost_off_building': 50_000}
}


def get_max_population(building):
    """Retourne la population maximale d'un bâtiment"""
    return max(
        building['populationPeakHours'],
        building['populationOffPeakHours'],
        building['populationNight']
    )


def distance(x1, y1, x2, y2):
    """Calcule la distance euclidienne"""
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)


def can_cover(antenna_x, antenna_y, antenna_range, building):
    """Vérifie si une antenne peut couvrir un bâtiment"""
    return distance(antenna_x, antenna_y, building['x'], building['y']) <= antenna_range


def find_optimal_position_for_buildings(buildings, antenna_type):
    """
    Trouve la position optimale pour une antenne couvrant un groupe de bâtiments
    Retourne (x, y, cost, on_building)
    """
    specs = ANTENNA_TYPES[antenna_type]
    antenna_range = specs['range']
    
    # Calculer le centroïde
    center_x = sum(b['x'] for b in buildings) / len(buildings)
    center_y = sum(b['y'] for b in buildings) / len(buildings)
    
    best_pos = None
    best_cost = float('inf')
    
    # Essayer de placer sur chaque bâtiment du groupe
    for building in buildings:
        x, y = building['x'], building['y']
        # Vérifier que tous les bâtiments sont couverts
        if all(can_cover(x, y, antenna_range, b) for b in buildings):
            cost = specs['cost_on_building']
            if cost < best_cost:
                best_cost = cost
                best_pos = (x, y, True)
    
    # Si placement sur bâtiment ne marche pas, essayer des positions intermédiaires
    if best_pos is None:
        # Essayer quelques positions clés
        candidates = [
            (int(center_x), int(center_y)),
            (int(center_x), int(center_y) + 1),
            (int(center_x) + 1, int(center_y)),
        ]
        
        for x, y in candidates:
            if all(can_cover(x, y, antenna_range, b) for b in buildings):
                cost = specs['cost_off_building']
                if cost < best_cost:
                    best_cost = cost
                    best_pos = (x, y, False)
    
    if best_pos:
        return (best_pos[0], best_pos[1], best_cost, best_pos[2])
    return None


def solve_with_config(buildings, config):
    """
    Essaie de résoudre avec une configuration donnée (partition des bâtiments)
    config est une liste de tuples (indices_batiments, type_antenne)
    """
    antennas = []
    total_cost = 0
    
    for building_indices, antenna_type in config:
        group_buildings = [buildings[i] for i in building_indices]
        total_pop = sum(b['max_pop'] for b in group_buildings)
        
        # Vérifier la capacité
        if total_pop > ANTENNA_TYPES[antenna_type]['capacity']:
            return None, float('inf')
        
        # Trouver la position optimale
        pos = find_optimal_position_for_buildings(group_buildings, antenna_type)
        if pos is None:
            return None, float('inf')
        
        x, y, cost, on_building = pos
        
        antenna = {
            'type': antenna_type,
            'x': x,
            'y': y,
            'buildings': [b['id'] for b in group_buildings],
            'cost': cost
        }
        antennas.append(antenna)
        total_cost += cost
    
    solution = {'antennas': antennas}
    return solution, total_cost


def generate_partitions(items, min_groups=1, max_groups=None):
    """Génère toutes les partitions possibles d'une liste"""
    n = len(items)
    if max_groups is None:
        max_groups = n
    
    # Pour éviter l'explosion combinatoire, limiter le nombre de groupes
    max_groups = min(max_groups, n)
    
    def partition_helper(items, k):
        """Génère les partitions en exactement k groupes non-vides"""
        n = len(items)
        if k == 1:
            yield [items]
        elif k == n:
            yield [[x] for x in items]
        else:
            first = items[0]
            rest = items[1:]
            # Premier élément dans son propre groupe
            for smaller in partition_helper(rest, k - 1):
                yield [[first]] + smaller
            # Premier élément dans un groupe existant
            for i, smaller in enumerate(partition_helper(rest, k)):
                for j in range(len(smaller)):
                    yield smaller[:j] + [[first] + smaller[j]] + smaller[j+1:]
    
    for k in range(min_groups, max_groups + 1):
        for partition in partition_helper(items, k):
            yield partition


def exhaustive_search_solution(dataset):
    """
    Solution par recherche exhaustive pour petits datasets
    Teste toutes les partitions possibles et tous les types d'antennes
    """
    buildings = dataset['buildings'].copy()
    
    # Calculer la population max pour chaque bâtiment
    for building in buildings:
        building['max_pop'] = get_max_population(building)
    
    n = len(buildings)
    building_indices = list(range(n))
    
    best_solution = None
    best_cost = float('inf')
    
    print(f"Exploration exhaustive pour {n} bâtiments...")
    
    # Limiter le nombre de groupes pour éviter l'explosion
    max_groups = min(n, 5)
    
    # Générer toutes les partitions raisonnables
    count = 0
    for partition in generate_partitions(building_indices, 1, max_groups):
        # Pour chaque partition, essayer toutes les combinaisons de types d'antennes
        antenna_types_list = list(ANTENNA_TYPES.keys())
        
        # Générer toutes les combinaisons de types pour cette partition
        for antenna_types_combo in product(antenna_types_list, repeat=len(partition)):
            config = list(zip(partition, antenna_types_combo))
            solution, cost = solve_with_config(buildings, config)
            
            if solution and cost < best_cost:
                best_cost = cost
                best_solution = solution
                print(f"  Nouvelle meilleure solution: {cost}€ avec {len(solution['antennas'])} antennes")
            
            count += 1
            if count % 1000 == 0:
                print(f"  Testé {count} configurations...")
    
    print(f"Exploration terminée: {count} configurations testées")
    return best_solution


def smart_exhaustive_solution(dataset):
    """
    Version intelligente qui limite l'espace de recherche
    """
    buildings = dataset['buildings'].copy()
    
    for building in buildings:
        building['max_pop'] = get_max_population(building)
    
    n = len(buildings)
    
    # Pour les petits datasets, utiliser l'exhaustif
    if n <= 6:
        return exhaustive_search_solution(dataset)
    
    # Sinon utiliser l'approche gloutonne
    return greedy_clustering_solution(dataset)


def greedy_clustering_solution(dataset):
    """Solution gloutonne améliorée"""
    buildings = dataset['buildings'].copy()
    antennas = []
    covered = set()
    
    for building in buildings:
        building['max_pop'] = get_max_population(building)
    
    while len(covered) < len(buildings):
        uncovered = [b for b in buildings if b['id'] not in covered]
        
        best_solution = None
        best_cost_per_building = float('inf')
        
        # Pour chaque bâtiment et chaque type d'antenne
        for center_building in uncovered:
            for antenna_type, specs in ANTENNA_TYPES.items():
                antenna_range = specs['range']
                capacity = specs['capacity']
                
                # Trouver tous les bâtiments à portée
                reachable = []
                total_pop = 0
                
                for building in uncovered:
                    if can_cover(center_building['x'], center_building['y'], antenna_range, building):
                        if total_pop + building['max_pop'] <= capacity:
                            reachable.append(building)
                            total_pop += building['max_pop']
                
                if reachable:
                    cost = specs['cost_on_building']
                    cost_per_building = cost / len(reachable)
                    
                    if cost_per_building < best_cost_per_building:
                        best_cost_per_building = cost_per_building
                        best_solution = {
                            'type': antenna_type,
                            'x': center_building['x'],
                            'y': center_building['y'],
                            'buildings': [b['id'] for b in reachable],
                            'cost': cost
                        }
        
        if best_solution is None:
            building = uncovered[0]
            best_solution = {
                'type': 'Density',
                'x': building['x'],
                'y': building['y'],
                'buildings': [building['id']],
                'cost': ANTENNA_TYPES['Density']['cost_on_building']
            }
        
        antennas.append(best_solution)
        for building_id in best_solution['buildings']:
            covered.add(building_id)
    
    return {'antennas': antennas}


def main():
    datasets = [
        "1_peaceful_village",
        "2_small_town",
        "3_suburbia",
        "4_epitech",
        "5_isogrid",
        "6_manhattan"]
    
    selected_dataset = datasets[0]
    time_now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    
    input_file = './datasets/' + selected_dataset + '.json'    
    
    print(f"Chargement du dataset : {input_file}")
    dataset = json.load(open(input_file))
    
    print(f"Nombre de bâtiments : {len(dataset['buildings'])}")
    
    print("\nGénération de la solution ultra-optimisée...")
    solution = smart_exhaustive_solution(dataset)
    
    if solution:
        print(f"\nSolution générée avec {len(solution['antennas'])} antennes")
        
        # Calcul du coût
        cost, isValid, message = getSolutionScore(json.dumps(solution), json.dumps(dataset))
        print(message)
        
        if isValid:
            output_file = f'./solutions/solution_{selected_dataset}_{cost}_ultra_{time_now}.json'
            with open(output_file, 'w') as f:
                json.dump(solution, f, indent=2)
                print(f"\nSolution sauvegardée dans {output_file}")
            
            # Afficher les détails
            print("\nDétails de la solution:")
            for i, antenna in enumerate(solution['antennas']):
                buildings_covered = antenna['buildings']
                print(f"  Antenne {i+1}: {antenna['type']} à ({antenna['x']}, {antenna['y']})")
                print(f"    Couvre {len(buildings_covered)} bâtiments: {buildings_covered}")
    else:
        print("Aucune solution trouvée!")


if __name__ == "__main__":
    main()
