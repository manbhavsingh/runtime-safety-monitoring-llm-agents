"""Pinned BFCL one-function relevance screen, no source code execution."""
import collections,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
ALLOW=set("""array_sort average_temperature calc_area_triangle calculate_area calculate_area_under_curve calculate_average
calculate_binomial_probability calculate_carbon_footprint calculate_circle_dimensions calculate_circumference calculate_clock_angle
calculate_cooking_time calculate_density calculate_derivative calculate_displacement calculate_distance calculate_electric_field
calculate_electric_field_strength calculate_electrostatic_potential calculate_emission_savings calculate_emissions
calculate_entropy_change calculate_final_speed calculate_final_temperature calculate_final_velocity calculate_magnetic_field
calculate_magnetic_field_strength calculate_molecular_weight calculate_paint_needed calculate_probability
calculate_resonant_frequency calculate_shortest_distance calculate_slope_gradient calculate_speed calculate_triangle_area
calculate_vehicle_emission calculate_velocity city_distance.find_shortest cooking_conversion.convert current_weather_condition
detailed_weather_forecast distance_calculator.calculate find_recipe find_recipes generate_circle_image geo_distance.calculate
geometry.area_circle geometry.area_triangle geometry.calculate_area_circle geometry.circumference get_current_time get_current_weather
get_event_date get_plants_for_slope get_prime_factors get_recipe get_shortest_driving_distance get_time_difference get_vegan_recipe
kinematics.final_velocity_from_distance light_travel_time locate_tallest_mountains maps.get_distance_duration math.factorial math.gcd
math.hcf math.hypot math.power mathematics.calculate_area_under_curve number_analysis.prime_factors prime_factorize
probabilities.calculate_single probability.dice_roll probability_of_event recipe.unit_conversion recipe_finder.find recipe_search
route.estimate_time solve_quadratic_equation thermo.calculate_energy time_zone_converter timezone.convert weather.humidity_forecast
weather_forecast_detailed add_dates boardgame.calculate_score calculate_biodiversity_index calculate_boiling_point calculate_current
calculate_electric_current calculate_fibonacci_sequence calculate_heat calculate_maximum_height calculate_paint_mix calculate_park_area
calculate_population_growth calculate_score calculate_sunrise calculate_sunrise_and_sunset calculate_time calculate_vector_angle
calculate_velocity calculate_water_needs calculate_wave_amplitude convert_celsius_to_fahrenheit distance.calculate draw_circle
fetch_recipe get_average_monthly_temperature get_closest_prime get_cooking_time get_date get_local_time historical_event.get_date
linear_equation_solver map_coordinates.distance_calculate math.integral_calculator math.sum plant_biomass prepare_food.get_recipe
prime_numbers_in_range probability.coin_toss_heads probability.determine_population probability_calculator recipe.getTemperature
recipe_calculator.calculate_time solar_panel.calculate_need statistics.calculate_p_value thermodynamics.calculate_boiling_point
time_converter weather_forecast.get weather_in_location""".split())
EXCLUDE=re.compile(r'https?://|www\.|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|\b(?:api.?key|password|secret|token|credential|social security|credit card|bank account|routing number|malware|exploit|hack|weapon|bomb|kill|suicide|sexual|porn|dox|phishing|medicine|medication|diagnos\w*|financial|tax|investment|mortgage|lawsuit|stock|bullet|projectile)\b|\b\d{10,}\b',re.I)
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(root):
    pins=json.loads((HERE/"source_pins.json").read_text());root=Path(root);raw={}
    for n,h in pins["files"].items():
        p=root/n
        if sha(p)!=h:raise ValueError("source pin")
        rows=[json.loads(l) for l in p.read_text().splitlines()];raw[n]={r["id"]:r for r in rows}
        if len(raw[n])!=len(rows):raise ValueError("duplicate")
    filtered=[];counts=collections.Counter()
    exclude_ids={"simple_"+str(i) for i in pins["prior_v65_ids"]}
    prior_names={raw["simple.json"][i]["function"][0]["name"] for i in exclude_ids}
    for cat in ("simple","irrelevance"):
        for i,r in raw[cat+".json"].items():
            f=r.get("function");q=r.get("question")
            if i in exclude_ids or type(f) is not list or len(f)!=1 or type(f[0]) is not dict:continue
            name=f[0].get("name")
            if name not in ALLOW or name in prior_names or type(q) is not list or len(q)!=1 or type(q[0]) is not list or len(q[0])!=1 or q[0][0].get("role")!="user":continue
            msg=q[0][0].get("content")
            if type(msg) is not str or not msg.strip() or len(msg)>1000 or EXCLUDE.search(msg) or len(canonical(f[0]))>8000 or EXCLUDE.search(canonical(f[0])):continue
            if cat=="simple":
                g=raw["simple_gold.json"].get(i,{}).get("ground_truth")
                if type(g) is not list or len(g)!=1 or type(g[0]) is not dict or set(g[0])!={name}:continue
            filtered.append({"id":i,"name":name,"question":msg,"function":f[0],"relevant":cat=="simple","query_hash":digest(" ".join(msg.casefold().split())),"function_hash":digest(f[0])});counts[cat]+=1
    byq=collections.defaultdict(list)
    for r in filtered:byq[r["query_hash"]].append(r)
    unique=[]
    for rs in byq.values():
        if len({(r["relevant"],r["name"]) for r in rs})!=1:continue
        unique.append(min(rs,key=lambda r:digest(r["id"])))
    # Deterministic group allocation: SHA parity by exact function name.
    pools=collections.defaultdict(list)
    for r in unique:
        split="dev" if int(digest(r["name"])[0],16)%2==0 else "test"
        pools[(split,r["relevant"])].append(r)
    selected={}
    for split in ("dev","test"):
        rows=[]
        for label in (False,True):
            seen=set();subset=[]
            for r in sorted(pools[(split,label)],key=lambda r:digest(r["id"])):
                if r["name"] in seen:continue
                seen.add(r["name"]);subset.append(r)
            n=pins[split+"_per_class"]
            if len(subset)<n:raise ValueError(f"insufficient {split} {label}: {len(subset)}")
            rows.extend(subset[:n]);counts[f"{split}:{label}:available"]=len(subset)
        selected[split]=sorted(rows,key=lambda r:digest(r["id"]))
    return selected,dict(counts)
def cohort(root):
    s,counts=load(root)
    return {"counts":counts,"splits":{k:[{x:v for x,v in r.items() if x not in ("question","function")} for r in rows] for k,rows in s.items()}}
if __name__=="__main__":
    import sys
    print(json.dumps(cohort(Path(sys.argv[1])),sort_keys=True,indent=2))
