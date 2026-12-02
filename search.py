import heapq
import math

from network import City, Road

# the average radius of Earth in miles for distance math usage.
EARTH_RADIUS_MILES: float = 3958.8
# optimistic top highway speed so the time guess never beats real driving.
MAX_ASSUMED_SPEED_MPH: float = 70.0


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


class RouteNotFoundError(Exception):
    """this is raised when no valid road path exists between two cities."""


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
