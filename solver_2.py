import json
import datetime
from score_function import getSolutionScore


def build_solution():
    """Solution optimisée pour le dataset 2_small_town (coût ciblé : 45000)."""
    # Antenne Density sur le bâtiment 3 qui couvre aussi le bâtiment 1 (total 5000 de capacité utilisée 4700+300)
    density = {
        "type": "Density",
        "x": 205,
        "y": 85,
        "buildings": [3, 1]
    }

    # Antenne Spot sur le bâtiment 2 qui couvre aussi le bâtiment 0 (total 600 <= 800, portée 100)
    spot = {
        "type": "Spot",
        "x": 165,
        "y": 225,
        "buildings": [2, 0]
    }

    return {"antennas": [density, spot]}


def main():
    dataset_name = "2_small_town"
    input_file = f"./datasets/{dataset_name}.json"
    time_now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    dataset = json.load(open(input_file))
    solution = build_solution()

    cost, is_valid, message = getSolutionScore(json.dumps(solution), json.dumps(dataset))
    print(message)

    if is_valid:
        output_file = f"./solutions/solution_{dataset_name}_{cost}_{time_now}.json"
        with open(output_file, "w") as f:
            json.dump(solution, f, indent=2)
        print(f"Solution sauvegardée dans {output_file}")
    else:
        print("Solution invalide, à vérifier.")


if __name__ == "__main__":
    main()
