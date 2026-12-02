"""
11/23/26
Description: this is a program that uses A* algorith to find best path between cities in Oregon/Washington
"""
import heapq
import math
import tkinter as tk
from tkinter import ttk
# the average radius of Earth in miles for distance math usage.
EARTH_RADIUS_MILES: float = 3958.8
# optimistic top highway speed so the time guess never beats real driving.
MAX_ASSUMED_SPEED_MPH: float = 70.0
class RouteNotFoundError(Exception):
    """this is raised when no valid road path exists between two cities."""
class City:
    """this represents a city node in the Washington and Oregon road network.

    and it stores the city name, state abbreviation, geographic coordinates, and
    outgoing road segments starting from this city.
    """
    name: str
    state: str
    latitude: float
    longitude: float
    outgoing_roads: list["Road"]
    def __init__(
        self,
        name: str,
        state: str,
        latitude: float,
        longitude: float,
    ) -> None:
        self.name = name
        self.state = state
        self.latitude = latitude
        self.longitude = longitude
        # start with an empty list of roads leaving this specific city
        self.outgoing_roads = []
    def add_outgoing_road(self, road: "Road") -> None:
        # then attach a road leaving this city to its list of roads
        self.outgoing_roads.append(road)
class Road:
    """this represents a highway or road segment connecting two cities.

    and it stores the origin city, destination city, road name, and travel time
    cost in minutes.
    """
    origin: City
    destination: City
    road_name: str
    travel_minutes: float
    def __init__(
        self,
        origin: City,
        destination: City,
        road_name: str,
        travel_minutes: float,
    ) -> None:
        self.origin = origin
        self.destination = destination
        self.road_name = road_name
        self.travel_minutes = travel_minutes
class NavigationResult:
    """this stores the optimal route output produced by the A* search.

    and it holds the ordered list of road segments traversed, the ordered list of
    stops along the way, and the total travel time cost in minutes.
    """
    roads: list[Road]
    stops: list[str]
    total_minutes: float
    def __init__(
        self,
        roads: list[Road],
        stops: list[str],
        total_minutes: float,
    ) -> None:
        self.roads = roads
        self.stops = stops
        self.total_minutes = total_minutes
class RouteNavigatorApp:
    """Tkinter desktop window for running A* interstate route queries.

    it holds the city graph, sorted city list, root window reference, and UI
    widgets for selecting start/end cities, executing search, and viewing
    stops and travel time cost.
    """
    root: tk.Tk
    cities: dict[str, City]
    city_names: list[str]
    start_var: tk.StringVar
    goal_var: tk.StringVar
    result_text: tk.Text
    def __init__(self, root: tk.Tk, cities: dict[str, City]) -> None:
        self.root = root
        self.cities = cities
        # put city names in alphabetical order for the dropdown menus
        self.city_names = sorted(cities.keys())
        self.start_var = tk.StringVar(value=self.city_names[0])
        self.goal_var = tk.StringVar(value=self.city_names[1])
        self.result_text = tk.Text(root)
        self._build_ui()
    def _build_ui(self) -> None:
        # set window title and starting size
        self.root.title("WA & OR Interstate Route Finder (A*)")
        self.root.geometry("580x420")
        # main container box inside the window
        main_frame: ttk.Frame = ttk.Frame(self.root, padding="16")
        main_frame.pack(fill=tk.BOTH, expand=True)
        # header text at the top
        title_label: ttk.Label = ttk.Label(
            main_frame,
            text="Washington & Oregon Interstate Navigation",
            font=("TkDefaultFont", 13, "bold"),
        )
        title_label.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 12))
        # dropdown here for picking where the trip starts.
        start_label: ttk.Label = ttk.Label(main_frame, text="Starting City:")
        start_label.grid(row=1, column=0, sticky=tk.W, pady=6)
        start_combo: ttk.Combobox = ttk.Combobox(
            main_frame,
            textvariable=self.start_var,
            values=self.city_names,
            state="readonly",
            width=30,
        )
        start_combo.grid(row=1, column=1, sticky=tk.W, padx=(8, 0), pady=6)
        # dropdown for picking where the trip ends as well
        goal_label: ttk.Label = ttk.Label(main_frame, text="Destination City:")
        goal_label.grid(row=2, column=0, sticky=tk.W, pady=6)
        goal_combo: ttk.Combobox = ttk.Combobox(
            main_frame,
            textvariable=self.goal_var,
            values=self.city_names,
            state="readonly",
            width=30,
        )
        goal_combo.grid(row=2, column=1, sticky=tk.W, padx=(8, 0), pady=6)
        # button that runs A* when clicked
        run_button: ttk.Button = ttk.Button(
            main_frame,
            text="Find Best Route",
            command=self._handle_find_route,
        )
        run_button.grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=(12, 12))
        # label above the results box
        output_label: ttk.Label = ttk.Label(
            main_frame,
            text="Route Stops & Travel Time Cost:",
            font=("TkDefaultFont", 10, "bold"),
        )
        output_label.grid(row=4, column=0, columnspan=2, sticky=tk.W, pady=(0, 4))
        # is replace placeholder text box with a read only results box
        self.result_text.destroy()
        self.result_text = tk.Text(
            main_frame,
            height=12,
            width=64,
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.result_text.grid(row=5, column=0, columnspan=2, sticky=tk.NSEW)
        # let the results box stretch when the window is resized
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(5, weight=1)
    def _set_output(self, content: str) -> None:
        # will temporarily unlock text box so we can update what is shown
        self.result_text.configure(state=tk.NORMAL)
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, content)
        # will lock text box again so the user cannot accidentally edit results
        self.result_text.configure(state=tk.DISABLED)
    def _handle_find_route(self) -> None:
        """runs A* for the selected start and destination cities and displays output."""
        start_name: str = self.start_var.get()
        goal_name: str = self.goal_var.get()
        try:
            result: NavigationResult = findShortestPathAStar(
                self.cities,
                start_name,
                goal_name,
            )
        except RouteNotFoundError as exc:
            self._set_output(f"{exc}\n")
            return
        formatted_output: str = formatNavigationSummary(self.cities, result)
        self._set_output(formatted_output)
def haversineMiles(
    lat_one: float,
    lon_one: float,
    lat_two: float,
    lon_two: float,
) -> float:
    """this computes great-circle distance in miles via the Haversine formula.

    the args are lat_one which is latitude of the first location in decimal degrees.
    lon_one which is longitude of the first location in decimal degrees.
    lat_two which is latitude of the second location in decimal degrees.
    and lon_two which is longitude of the second location in decimal degrees.

    and it returns great circle distance between the two locations as a float in miles.
    """
    # math trig functions in python expect radians and not degrees
    phi_one: float = math.radians(lat_one)
    phi_two: float = math.radians(lat_two)
    delta_phi: float = math.radians(lat_two - lat_one)
    delta_lambda: float = math.radians(lon_two - lon_one)
    # this is the haversine formula pieces for straight line distance over a sphere below
    haversine_a: float = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi_one) * math.cos(phi_two) * math.sin(delta_lambda / 2.0) ** 2
    )
    central_angle: float = 2.0 * math.atan2(
        math.sqrt(haversine_a),
        math.sqrt(1.0 - haversine_a),
    )
    return EARTH_RADIUS_MILES * central_angle
def estimateHeuristicMinutes(start_city: City, goal_city: City) -> float:
    """this estimates admissible remaining travel time in minutes for A*.

    the args are start_city for current city node during searcha and goal_city
    for the target destination city node.

    and it returns lower bound travel time in minutes as a float.
    """
    # find straight line distance and then divides by top speed to guess shortest time
    distance_miles: float = haversineMiles(
        start_city.latitude,
        start_city.longitude,
        goal_city.latitude,
        goal_city.longitude,
    )
    return (distance_miles / MAX_ASSUMED_SPEED_MPH) * 60.0
def addBidirectionalRoad(
    cities: dict[str, City],
    city_a_name: str,
    city_b_name: str,
    road_name: str,
    travel_minutes: float,
) -> None:
    """this adds a two-way road connection between two cities in the graph.

    the args are cities for mapping from city name to City object. city_a_name for the name of the first city.
    city_b_name for the name of the second city. then road_name for highway or road name connecting both cities.
    and then travel_minutes for the travel time cost in minutes in each direction.

    this raises KeyError if either city name doesn't exist.
    """
    city_a: City = cities[city_a_name]
    city_b: City = cities[city_b_name]
    # adds a road going A to B and another going B to A so travel works both ways
    city_a.add_outgoing_road(Road(city_a, city_b, road_name, travel_minutes))
    city_b.add_outgoing_road(Road(city_b, city_a, road_name, travel_minutes))
def buildWorldGraph() -> dict[str, City]:
    """this creates Washington and Oregon cities and connects them with roads.

    and returns the dictionary mapping each city name to its 'City' instance.
    """
    # the list of cities (name, state, latitude, longitude)
    city_specs: list[tuple[str, str, float, float]] = [
        ("Seattle", "WA", 47.608013, -122.335167),
        ("Tacoma", "WA", 47.258728, -122.465973),
        ("Yakima", "WA", 46.602070, -120.505898),
        ("Richland", "WA", 46.280420, -119.275199),
        ("Pasco", "WA", 46.230505, -119.092231),
        ("Moses Lake", "WA", 47.130171, -119.278097),
        ("Olympia", "WA", 47.037872, -122.900696),
        ("Bremerton", "WA", 47.564994, -122.626959),
        ("Everett", "WA", 47.979201, -122.201544),
        ("Leavenworth", "WA", 47.596233, -120.661476),
        ("Portland", "OR", 45.523064, -122.676483),
        ("Salem", "OR", 44.944099, -123.040283),
        ("Eugene", "OR", 44.052071, -123.086754),
        ("Hillsboro", "OR", 45.522896, -122.989830),
        ("Gresham", "OR", 45.510185, -122.452385),
        ("Bend", "OR", 44.058174, -121.315308),
        ("Beaverton", "OR", 45.485168, -122.804489),
        ("Medford", "OR", 42.326515, -122.875595),
        ("Corvallis", "OR", 44.564568, -123.262047),
        ("Springfield", "OR", 44.046204, -123.023346),
    ]
    # this creates a City object for every city in the list
    cities: dict[str, City] = {}
    for name, state, lat, lon in city_specs:
        cities[name] = City(name, state, lat, lon)
    # then list of roads via the help of google maps (city_1, city_2, highway_name, minutes_to_drive)
    road_specs: list[tuple[str, str, str, float]] = [
        ("Everett", "Seattle", "I-5", 35.0),
        ("Seattle", "Tacoma", "I-5", 45.0),
        ("Tacoma", "Olympia", "I-5", 40.0),
        ("Tacoma", "Bremerton", "SR-16", 45.0),
        ("Olympia", "Bremerton", "SR-3", 65.0),
        ("Everett", "Leavenworth", "US-2", 125.0),
        ("Seattle", "Leavenworth", "US-2 / SR-522", 135.0),
        ("Seattle", "Yakima", "I-90 / I-82", 145.0),
        ("Leavenworth", "Moses Lake", "US-2 / I-90", 110.0),
        ("Moses Lake", "Yakima", "I-90 / I-82", 100.0),
        ("Moses Lake", "Pasco", "I-90 / US-395", 95.0),
        ("Yakima", "Richland", "I-82", 75.0),
        ("Richland", "Pasco", "I-182", 18.0),
        ("Olympia", "Portland", "I-5", 125.0),
        ("Pasco", "Gresham", "I-82 / I-84", 215.0),
        ("Portland", "Gresham", "I-84", 25.0),
        ("Portland", "Beaverton", "US-26", 18.0),
        ("Beaverton", "Hillsboro", "US-26 / OR-8", 20.0),
        ("Hillsboro", "Portland", "US-26", 30.0),
        ("Beaverton", "Gresham", "OR-217 / I-205", 35.0),
        ("Portland", "Salem", "I-5", 55.0),
        ("Salem", "Corvallis", "OR-99W", 45.0),
        ("Corvallis", "Eugene", "OR-99W", 50.0),
        ("Salem", "Eugene", "I-5", 70.0),
        ("Eugene", "Springfield", "I-105 / OR-126", 12.0),
        ("Springfield", "Bend", "US-126 / US-20", 130.0),
        ("Gresham", "Bend", "US-26 / US-97", 175.0),
        ("Eugene", "Medford", "I-5", 165.0),
        ("Bend", "Medford", "US-97 / OR-62", 185.0),
    ]
    # then hook up all roads between cities
    for city_a, city_b, road_name, minutes in road_specs:
        addBidirectionalRoad(cities, city_a, city_b, road_name, minutes)
    return cities
def reconstructPath(
    came_from: dict[str, tuple[str, Road]],
    start_name: str,
    goal_name: str,
    total_minutes: float,
) -> NavigationResult:
    """this reconstructs the ordered stops and roads from A* predecessor pointers

    and its args are came_from which is the mapping from visited city name to (previous_city, road_used).
    start_name which is the name of the starting city. goal_name which is the name of the destination city.
    total_minutes which is the cumulative travel time cost in minutes to reach goal_name.

    this will return a NavigationResult containing roads and stops and total_minutes.
    """
    roads: list[Road] = []
    stops: list[str] = [goal_name]
    current_name: str = goal_name
    # will walk backward from destination to start using saved breadcrumb links essentially
    while current_name != start_name:
        parent_name, road_used = came_from[current_name]
        roads.append(road_used)
        stops.append(parent_name)
        current_name = parent_name
    # will flip lists so they read from start to finish
    roads.reverse()
    stops.reverse()
    return NavigationResult(roads, stops, total_minutes)
def findShortestPathAStar(
    cities: dict[str, City],
    start_name: str,
    goal_name: str,
) -> NavigationResult:
    """this computes the minimum time route between two cities using A* search.

    the args are cities which is mapping from city name to City object. start_name which is Name of the starting city.
    and goal_name which is Name of the destination city.

    and it will return a NavigationResult with the optimal road segments
    and stops along the way and total travel time cost in minutes.

    also raises it KeyError if start_name or goal_name is not in cities
    and RouteNotFoundError if no path connects start_name to goal_name.
    """
    start_city: City = cities[start_name]
    goal_city: City = cities[goal_name]
    # says if start and end are the same city then no driving is needed basically
    if start_name == goal_name:
        return NavigationResult([], [start_name], 0.0)
    # priority queue always picks the city with the lowest total time thats estimated
    open_heap: list[tuple[float, int, str]] = []
    tie_breaker: int = 0
    initial_h: float = estimateHeuristicMinutes(start_city, goal_city)
    heapq.heappush(open_heap, (initial_h, tie_breaker, start_name))
    # will track best previous city and fastest time so far and already finished cities as well
    came_from: dict[str, tuple[str, Road]] = {}
    g_score: dict[str, float] = {start_name: 0.0}
    closed_set: set[str] = set()
    while open_heap:
        _, _, current_name = heapq.heappop(open_heap)
        if current_name in closed_set:
            continue
        # found the fastest path to the goal city
        if current_name == goal_name:
            return reconstructPath(came_from, start_name, goal_name, g_score[goal_name])
        closed_set.add(current_name)
        current_city: City = cities[current_name]
        current_g: float = g_score[current_name]
        # now check every road leaving the current city
        for road in current_city.outgoing_roads:
            neighbor_name: str = road.destination.name
            if neighbor_name in closed_set:
                continue
            # the total time if we drive down this road next
            tentative_g: float = current_g + road.travel_minutes
            known_g: float = g_score.get(neighbor_name, math.inf)
            # will save this path if it is faster than any earlier way to this city
            if tentative_g < known_g:
                came_from[neighbor_name] = (current_name, road)
                g_score[neighbor_name] = tentative_g
                heuristic_minutes: float = estimateHeuristicMinutes(
                    road.destination,
                    goal_city,
                )
                f_score: float = tentative_g + heuristic_minutes
                tie_breaker += 1
                heapq.heappush(open_heap, (f_score, tie_breaker, neighbor_name))
    raise RouteNotFoundError(f"No route found from {start_name} to {goal_name}.")
def formatDuration(total_minutes: float) -> str:
    """this formats a duration in minutes into a human-readable cost string.
    and its args are total_minutes which is travel time cost in minutes.

    and will return the formatted string showing hours and minutes and essentially the total minutes/time.
    """
    # round to whole minutes and then split into hours and leftover minutes essentially
    rounded_minutes: int = int(round(total_minutes))
    hours: int = rounded_minutes // 60
    minutes: int = rounded_minutes % 60
    if hours > 0:
        return f"{hours}h {minutes}m ({rounded_minutes} mins)"
    return f"{minutes} mins"
def formatNavigationSummary(
    cities: dict[str, City],
    result: NavigationResult,
) -> str:
    """this formats stops along the way and total travel time cost for display.

    and the args are cities for mapping from city name to City object.
    and result which is the completed NavigationResult from findShortestPathAStar.

    and it returns the summary string listing stops and total time cost basically.
    """
    # this adds state code next to each city stop along the route
    stop_labels: list[str] = []
    for stop_name in result.stops:
        city_obj: City = cities[stop_name]
        stop_labels.append(f"{city_obj.name} ({city_obj.state})")
    stops_line: str = " -> ".join(stop_labels)
    cost_line: str = formatDuration(result.total_minutes)
    return f"Stops along the way:\n{stops_line}\n\nTotal travel time (cost): {cost_line}\n"
def main() -> None:
    """this initializes the city network and launches the Tkinter route UI"""
    # now it'll build the map data first and then start the Tkinter app window
    cities: dict[str, City] = buildWorldGraph()
    root: tk.Tk = tk.Tk()
    RouteNavigatorApp(root, cities)
    root.mainloop()
if __name__ == "__main__":
    main()