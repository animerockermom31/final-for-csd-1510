import json
import random
import math

def load_config(filename="config.json"):
    with open(filename, "r") as f:
        return json.load(f)


def get_int_input(prompt):
    """Get a safe integer from the user, re-prompting on invalid input."""
    while True:
        user_input = input(prompt)
        try:
            value = int(user_input)
            return value
        except ValueError:
            print("Please enter a whole number.")


def print_round_status(round_num, land, people, wheat, land_price):
    print("\n" + "-" * 40)
    print(f"Round {round_num}")
    print(f"Land: {land} acres")
    print(f"Population: {people} people")
    print(f"Wheat: {wheat} bushels")
    print(f"Land price this round: {land_price} bushels per acre")
    print("-" * 40)


def handle_land_transaction(land, wheat, land_price):
    """
    Ask how many acres to buy/sell.
    Positive = buy, negative = sell.
    Enforce constraints.
    """
    while True:
        acres = get_int_input(
            "How many acres of land do you want to buy (positive) or sell (negative)? "
        )

        if acres > 0:
            cost = acres * land_price
            if cost > wheat:
                print("You don't have enough wheat to buy that much land.")
                continue
            # valid buy
            land += acres
            wheat -= cost
            return land, wheat

        elif acres < 0:
            sell_amount = -acres
            if sell_amount > land:
                print("You can't sell more land than you own.")
                continue
            # valid sell
            land -= sell_amount
            wheat += sell_amount * land_price
            return land, wheat

        else:
            # 0 acres is allowed (no transaction)
            return land, wheat


def handle_farming(land, people, wheat, acres_per_person, seed_wheat_per_acre):
    """
    Ask how many acres to farm.
    Constraints:
      - Each person can farm up to acres_per_person.
      - Each acre requires seed_wheat_per_acre bushels.
      - You can farm more acres than you own (per spec),
        but must have enough people and wheat.
    """
    max_farmable_by_people = people * acres_per_person

    while True:
        acres_to_farm = get_int_input("How many acres do you want to farm? ")

        if acres_to_farm < 0:
            print("You cannot farm a negative number of acres.")
            continue

        if acres_to_farm > max_farmable_by_people:
            print(
                f"You don't have enough people. "
                f"Max acres you can farm is {max_farmable_by_people}."
            )
            continue

        seed_required = acres_to_farm * seed_wheat_per_acre
        if seed_required > wheat:
            print(
                f"You don't have enough wheat for seeding. "
                f"You need {seed_required} bushels."
            )
            continue

        # valid farming choice
        wheat -= seed_required
        return acres_to_farm, wheat


def handle_feeding(people, wheat, food_per_person):
    """
    Ask how much wheat to use for food.
    Constraints:
      - Cannot use more wheat than you have.
    """
    while True:
        wheat_for_food = get_int_input("How many bushels of wheat will you use for food? ")

        if wheat_for_food < 0:
            print("You cannot feed a negative amount of wheat.")
            continue

        if wheat_for_food > wheat:
            print("You don't have that much wheat.")
            continue

        wheat -= wheat_for_food

        # compute starvation
        max_people_fed = wheat_for_food // food_per_person
        starved = max(0, people - max_people_fed)

        return wheat, starved


def harvest(acres_farmed, harvest_min, harvest_max):
    """
    Random harvest rate between harvest_min and harvest_max.
    Returns (harvest_rate, bushels_harvested).
    """
    rate = random.randint(harvest_min, harvest_max)
    harvested = acres_farmed * rate
    return rate, harvested


def apply_rats(wheat, rats_chance, rats_fraction):
    """
    10% chance (configurable) rats eat 25% (configurable) of wheat, rounded up.
    Returns (new_wheat, rats_eaten).
    """
    if random.random() < rats_chance:
        eaten = math.ceil(wheat * rats_fraction)
        wheat -= eaten
        return wheat, eaten
    else:
        return wheat, 0


def apply_plague(people, plague_chance, plague_fraction):
    """
    10% chance (configurable) plague kills 40% (configurable) of population, rounded up.
    Returns (new_people, plague_deaths).
    """
    if random.random() < plague_chance:
        deaths = math.ceil(people * plague_fraction)
        people -= deaths
        return people, deaths
    else:
        return people, 0


def check_end_conditions(
    round_num,
    max_rounds,
    people,
    starved_this_round,
    starting_people_this_round,
    starvation_loss_threshold,
):
    """
    Returns a tuple (ended, reason_string).
    Priority:
      1. population == 0
      2. starved > 45% of starting population
      3. round_num > max_rounds
    """
    # 1. Losing all population
    if people <= 0:
        return True, "All your people have died. Game over."

    # 2. Starving more than threshold of starting population
    if starting_people_this_round > 0:
        fraction_starved = starved_this_round / starting_people_this_round
        if fraction_starved > starvation_loss_threshold:
            return True, (
                f"More than {int(starvation_loss_threshold * 100)}% of your people "
                "starved this round. Game over."
            )

    # 3. End of round max_rounds
    if round_num >= max_rounds:
        return True, "End of round 10."

    return False, ""


def main():
    config = load_config()

    land = config["starting_land"]
    people = config["starting_people"]
    wheat = config["starting_wheat"]

    land_price_min = config["land_price_min"]
    land_price_max = config["land_price_max"]

    harvest_min = config["harvest_min"]
    harvest_max = config["harvest_max"]

    max_rounds = config["max_rounds"]

    food_per_person = config["food_per_person"]
    acres_per_person = config["acres_per_person"]
    seed_wheat_per_acre = config["seed_wheat_per_acre"]

    rats_chance = config["rats_chance"]
    rats_fraction = config["rats_fraction"]

    plague_chance = config["plague_chance"]
    plague_fraction = config["plague_fraction"]

    starvation_loss_threshold = config["starvation_loss_threshold"]

    total_starved = 0

    round_num = 1
    while True:
        # Random land price for this round
        land_price = random.randint(land_price_min, land_price_max)

        starting_people_this_round = people

        print_round_status(round_num, land, people, wheat, land_price)

        # 1. Land transaction
        land, wheat = handle_land_transaction(land, wheat, land_price)

        # 2. Farming
        acres_farmed, wheat = handle_farming(
            land, people, wheat, acres_per_person, seed_wheat_per_acre
        )

        # 3. Feeding
        wheat, starved_this_round = handle_feeding(people, wheat, food_per_person)
        total_starved += starved_this_round

        # 4. Harvest
        rate, harvested = harvest(acres_farmed, harvest_min, harvest_max)
        wheat += harvested
        print(f"\nHarvest rate: {rate} bushels per acre.")
        print(f"You harvested {harvested} bushels of wheat.")

        # 5. Starvation result
        print(f"People starved this round: {starved_this_round}")

        # Apply end conditions (population/starvation) BEFORE new arrivals/plague
        people -= starved_this_round

        ended, reason = check_end_conditions(
            round_num,
            max_rounds,
            people,
            starved_this_round,
            starting_people_this_round,
            starvation_loss_threshold,
        )

        if ended:
            if reason.startswith("End of round"):
                # End of round 10: show final stats
                print("\n" + "=" * 40)
                print("Game over: You have completed 10 rounds.")
                print(f"Final land: {land} acres")
                print(f"Final population: {max(0, people)} people")
                print(f"Final wheat: {wheat} bushels")
                print(f"Total people starved under your rule: {total_starved}")
                print("=" * 40)
            else:
                # Population loss or starvation loss: no extra info
                print("\n" + "=" * 40)
                print(reason)
                print("=" * 40)
            break

        # 6. New people arrive (only if game not ended yet)
        new_people = random.randint(1, 10)
        people += new_people
        print(f"New people arrived in the city: {new_people}")

        # 7. Rats event
        wheat, rats_eaten = apply_rats(wheat, rats_chance, rats_fraction)
        if rats_eaten > 0:
            print(f"Rats have eaten {rats_eaten} bushels of wheat!")

        # 8. Plague event
        people, plague_deaths = apply_plague(people, plague_chance, plague_fraction)
        if plague_deaths > 0:
            print(f"A plague has killed {plague_deaths} people!")

        # Proceed to next round
        round_num += 1


if __name__ == "__main__":
    main()

