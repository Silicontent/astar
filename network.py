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
