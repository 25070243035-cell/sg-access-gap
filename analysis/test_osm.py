import osmium

PBF_FILE = "data/raw/malaysia-singapore-brunei-261118.osm.pbf"

class OSMStats(osmium.SimpleHandler):

    def __init__(self):
        super().__init__()
        self.nodes = 0
        self.ways = 0
        self.relations = 0

    def node(self, n):
        self.nodes += 1

    def way(self, w):
        self.ways += 1

    def relation(self, r):
        self.relations += 1


handler = OSMStats()

print("Reading OSM PBF file...")

handler.apply_file(PBF_FILE)

print("\nOSM extraction statistics")
print("-------------------------")
print("Nodes:", handler.nodes)
print("Ways:", handler.ways)
print("Relations:", handler.relations)