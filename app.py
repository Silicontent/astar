"""
11/23/26
Description: this is a program that uses A* algorith to find best path between cities in Oregon/Washington
"""

import tkinter as tk
from tkinter import ttk

from network import City, Road
from search import NavigationResult, findShortestPathAStar, RouteNotFoundError


class RouteNavigatorApp:
    """Tkinter desktop window for running A* interstate route queries.

    it holds the city graph, sorted city list, root window reference, and UI
    widgets for selecting start/end ciRouteNavigatorAppties, executing search, and viewing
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
        self.city_names = self._gen_display_names(self.cities)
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
        # split used to remove state appended onto dropdown option
        start_name: str = self.start_var.get().split(",")[0]
        goal_name: str = self.goal_var.get().split(",")[0]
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

    def _gen_display_names(self, cities: dict[str, City]) -> list[str]:
        """combine city and state into one string for clearer dropdowns"""

        # final list of full city + state names
        full_names: list[str] = []

        for c in cities.values():
            full_names.append(f"{c.name}, {c.state}")

        # alphabetize cities for the dropdown menu
        return sorted(full_names)


def addBidirectionalRoad(
    cities: dict[str, City],
    city_a_name: str,
    city_b_name: str,
    road_name: str,
    travel_minutes: float,
) -> None:
    """Creates a two-way connection between two cities in the network.

    Args:
        cities: dictionary of city names indexing City objects
        city_a_name: string name of the first city to connect, used to search cities dict
        city_b_name: string name of the second city to connect, used to search cities dict
        road_name: string name of the road connecting both cities
        travel_minutes: how long it takes to travel between the two cities on this road in either direction

    Raises:
        KeyError: if either city name doesn't exist in the dictionary
    """

    city_a: City = cities[city_a_name]
    city_b: City = cities[city_b_name]

    # adds a road between City A and City B, along with a road between City B and City A
    # this facilitates bidirectionality in the graph
    city_a.add_outgoing_road(Road(city_a, city_b, road_name, travel_minutes))
    city_b.add_outgoing_road(Road(city_b, city_a, road_name, travel_minutes))


def buildWorldGraph() -> dict[str, City]:
    """Creates cities and roads specific to Washington and Oregon.

    This function creates cities in Washington and Oregon, then wires them together
    with roads. These roads are passed to the cities for use in the search algorithm.
    These cities are stored and return in a dictionary of city names indexing
    City objects.
    """

    # create the list of cities, (name, state, latitude, longitude)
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

    # use the list of information to generate city objects
    cities: dict[str, City] = {}
    for name, state, lat, lon in city_specs:
        # store each city in a dictionary with the city's name as the key
        cities[name] = City(name, state, lat, lon)

    # create list of roads (Google Maps coming in clutch), (city_1, city_2, highway_name, minutes_to_drive)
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

    # connect defined roads to City objects
    for city_a, city_b, road_name, minutes in road_specs:
        addBidirectionalRoad(cities, city_a, city_b, road_name, minutes)

    return cities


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
