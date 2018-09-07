import sys
import random
import time
import math
import datetime

def print_debug(s) :
    pass
    #print(s)

def millitime() :
    return int(round(time.time() * 1000))

floor = 0
wall = 1
goal = 2
directions = [(0,-1), (1, 0), (0, 1), (-1, 0)]

def move_pos(pos, dir) :
    return (pos[0] + dir[0], pos[1] + dir[1])
def opposite_dir(dir) :
    return (-dir[0], -dir[1])

class Cursor :
    def __init__(self, width,
                 height,
                 walls = None,
                 floors = set(),
                 boxes = [],
                 goals = [],
                 player_reach = set(),
                 score = 0.0,
                 terrain = 0.0,
                 w_count = 0,
                 g_count = 0,
                 b_count = 0,
                 evaluated = False,
                 next_actions = None,
                 move_sequence = []):
        self.width = width
        self.height = height
        #        self.tiles = []
        if walls == None :
            self.walls = set()
            for j in range(height) :
                for i in range(width) :
                    self.walls.add((i,j))
        else :
            self.walls = walls
        self.floors = floors
        self.boxes = boxes
        self.goals = goals
        self.player_reach = player_reach
        self.score = score
        self.terrain = terrain
        self.w_count = w_count
        self.g_count = g_count
        self.b_count = b_count
        self.evaluated = evaluated
        self.move_sequence = move_sequence
        if next_actions == None :
            self.next_actions = set()
            init_floor = (random.randint(0, width-1), random.randint(0, height-1))
            self.next_actions.add(PlaceFloor(init_floor))
        else :
            self.next_actions = next_actions

    def clone(self) :
        return Cursor(self.width,
                      self.height,
                      set(self.walls),
                      set(self.floors),
                      self.boxes[:],
                      self.goals[:],
                      set(self.player_reach),
                      self.score,
                      self.terrain,
                      self.w_count,
                      self.g_count,
                      self.b_count,
                      self.evaluated,
                      set(self.next_actions),
                      self.move_sequence[:])

    def test_pos(self, pos) :
        b = (pos[0] >= 0
                and pos[0] < self.width
                and pos[1] >= 0
                and pos[1] < self.height)
        return b
    def pos_to_index(self, pos) :
        return pos[1] * self.width + pos[0]
    def index_to_pos(self, index) :
        return (index % self.width, int(index / self.width))


    def place_floor(self, pos) :
        if self.test_pos(pos) :
            index = self.pos_to_index(pos)
#            self.tiles[index] = floor

            self.floors.add(pos)
            self.walls.discard(pos)
            self.next_actions.add(PlaceBox(pos))
            self.next_actions.add(PlacePlayer(pos))

            for dir in directions :
                new_pos = move_pos(pos, dir);
                if (new_pos in self.walls or not self.test_pos(new_pos)) :
                    if self.test_pos(new_pos) :
                        self.next_actions.add(PlaceFloor(new_pos))
                    self.terrain += 1
                elif new_pos in self.floors:
                    self.terrain -= 1
        else :
            raise ValueError("Cannot place floor here : " + str(pos))

    def place_box(self, pos) :
        if self.test_pos(pos) :
            self.boxes.append(pos)
            self.floors.discard(pos)

            for dir in directions :
                neigh = move_pos(pos, dir)
                if neigh in self.walls or not self.test_pos(neigh) :
                    self.terrain -= 1

            self.next_actions.discard(PlacePlayer(pos))

        else:
            raise ValueError("Cannot place box here : " + str(pos))

    def get_reach_from(self, pos) :
        reach = set([pos])
        queue = [pos]
        while len(queue) > 0 :
            next_pos = queue.pop()
            for dir in directions :
                neigh = move_pos(next_pos, dir)
                if neigh in self.floors and not neigh in reach :
                    queue.append(neigh)
                    reach.add(neigh)
        return reach

    def place_player(self, pos) :
        if self.test_pos(pos) :
            self.player_reach = self.get_reach_from(pos)
            self.goals = self.boxes[:]
            self.next_actions.clear()
            self.next_actions.add(Evaluate())

            bindex = 0
            for bpos in self.boxes :
                for dir in directions :
                    next_bpos = move_pos(bpos, dir)
                    next_ppos = move_pos(next_bpos, dir)
                    if next_bpos in self.floors and next_ppos in self.floors :
                        self.next_actions.add(MoveBox(bindex, dir))
                bindex += 1

        else:
            raise ValueError("Cannot place player here : " + str(pos))

    # Assuming that all these methods are called with valid arguments, btw
    def move_box(self, index, direction) :
        # Assuming that index is not out of bounds
        old_bpos = self.boxes[index]
        self.floors.add(old_bpos)
        bpos = move_pos(old_bpos, direction)
        self.floors.discard(bpos)
        self.boxes[index] = bpos
        self.player_reach = self.get_reach_from(move_pos(bpos, direction))
        self.move_sequence.append(MoveBox(index, direction))

        for dir in directions :
            old_neigh = move_pos(old_bpos, dir)
            new_neigh = move_pos(bpos, dir)
            if old_neigh in self.walls or not self.test_pos(old_neigh) :
                self.terrain += 1
            if new_neigh in self.walls or not self.test_pos(new_neigh) :
                self.terrain -= 1

        # TODO : need to decrement them too when a box moves back
        gpos = self.goals[index]
        x = gpos[0] if (direction[0] == 0) else old_bpos[0]
        y = gpos[1] if (direction[1] == 0) else old_bpos[1]
        (minx, maxx) = (min(x, bpos[0]), max(x, bpos[0]))
        (miny, maxy) = (min(y, bpos[1]), max(y, bpos[1]))
        for j in range(miny, maxy) :
            for i in range(minx, maxx) :
                if (i, j) in self.walls :
                    self.w_count += 1
                if (i,j) in self.boxes :
                    bindex = self.boxes.index((i,j))
                    if self.goals[bindex] == (i,j) :
                        self.w_count += 1
                        continue
                    self.b_count += 1
                if (i,j) in self.goals :
                    self.g_count += 1

        bindex = 0
        for bpos in self.boxes :
            for dir in directions :
                next_bpos = move_pos(bpos, dir)
                next_ppos = move_pos(next_bpos, dir)
                if next_bpos in self.player_reach and next_ppos in self.player_reach :
                    self.next_actions.add(MoveBox(bindex, dir))
                else:
                    self.next_actions.discard(MoveBox(bindex, dir))
            bindex += 1


    def refresh_score(self) :
        index = 0
        self.w_count = 0
        self.b_count = 0
        self.g_count = 0

        manhattan = 0

        for gpos in self.goals :
            bpos = self.boxes[index]
            index += 1
            (minx, maxx) = (min(bpos[0], gpos[0]), max(bpos[0], gpos[0]))
            (miny, maxy) = (min(bpos[1], gpos[1]), max(bpos[1], gpos[1]))
            manhattan += abs(bpos[0] - gpos[0]) + abs(bpos[1] - gpos[1])
            if bpos[0] == gpos[0] and bpos[1] == gpos[1] :
                continue
#            if minx == maxx or miny == maxy :
#                continue
            for y in range(miny, maxy + 1) :
                for x in range(minx, maxx + 1) :
                    if (x, y) in self.walls :
                        self.w_count += 1
                    if (x, y) in self.boxes :
                        bindex = self.boxes.index((x,y))
                        if self.goals[bindex] == (x, y) :
                            self.w_count += 1
                            continue
                        self.b_count += 1
                    if (x, y) in self.goals :
                        self.g_count += 1
            self.g_count -= 1
            self.b_count -= 1

        self.g_count = max(0, self.g_count)
        self.b_count = max(0, self.b_count)

        efficiency = 1000.0 / (1000.0 + len(self.move_sequence))
        efficiency = math.sqrt(len(self.move_sequence))
        efficiency = math.log(len(self.move_sequence) + 1)

        congestion = (  0.3 * self.w_count
                      + 1.0 * self.g_count
                      + 0.8 * (self.b_count + 0.5))


        if (self.terrain < 0) :
            print(self)
            print("terrain negative!")
            input("!!")

#        if (len(self.floors) > 0) :
#            terr = self.terrain / (10.0 + len(self.floors))
#        else :
#            terr = self.terrain

        trn = self.terrain / (1.0 * (self.width * self.height - len(self.walls)) + 1)
        trn = self.terrain

        self.score = (((efficiency ** 0.0) * congestion * trn) ** (1.0/2.0)) / 2.0
#        self.score = ((manhattan + (efficiency ** 0.0) * congestion * trn) ** (1.0/3.0)) / 2.0
#        self.score = math.sqrt(congestion * self.terrain) / 2.0

    def hash(self) :
        return hash((self.width, frozenset(self.walls), tuple(self.boxes), tuple(self.goals), frozenset(self.player_reach), self.evaluated))

    def evaluate(self) :
        self.evaluated = True
        #self.hsh = hash((self.hsh, "evaluated"))
        #self.refresh_score()
        self.next_actions.clear()


    def simulate(self) : # TODO find a way to use visited
        pass#print_debug(">> simulate()")
        while len(self.next_actions) > 0 :
            #pass#print_debug("next_actions.count : " + str(len(self.next_actions)))
            #s = ""
            #for action in self.next_actions :
            #    s += str(action) + ", "
            #pass#print_debug(s)
            action = random.sample(self.next_actions, 1)[0]
            pass#print_debug("   ... simulate " + str(action))
            #input()
            action.update_cursor(self)
        pass#print_debug("   ... Simulated cursor :\n" + str(self))

    def __eq__(self, other) :
        return isinstance(other, Cursor) and self.hash() == other.hash()

    def __str__(self) :
        s = ""
        for j in range(self.height) :
            for i in range(self.width) :
                if (i,j) in self.walls :
                    s += "#"
                if ((i,j) in self.goals
                    and (i, j) in self.boxes) :
                    s += "0"
                elif (i,j) in self.goals :
                    s += "."
                elif (i,j) in self.boxes :
                    s += "O"
                elif (i,j) in self.player_reach :
                    s += "_"
                elif (i,j) in self.floors :
                    s += " "
            s += "\n"
        s += "w, g, b : " + str((self.w_count, self.g_count, self.b_count)) + "\n"
        s += "terrain : " + str(self.terrain) + "\n"
        s += "score   : " + str(self.score) + "\n"
        s += "eval    : " + str(self.evaluated) + "\n"
        s += "hash    : " + str(self.hash()) + "\n"
        s += "moves   : " + str(len(self.move_sequence)) + "\n"
        s += "goals   : " + str(list(self.goals)) + "\n"
        s += "next_actions.count : " + str(len(self.next_actions)) + "\n"
        s += "next_actions : " + str(self.next_actions)
        return s

    def string_rep(self) :
        s = ""
        if len(self.player_reach) > 0 :
            pp = self.player_reach.pop()
            s += str(pp[0]) + "," + str(pp[1]) + "\n"
        else :
            s += "> Invalid; no player\n"
        for j in range(self.height) :
            for i in range(self.width) :
                if (i,j) in self.walls :
                    s += "#"
                elif ((i,j) in self.goals
                      and (i,j) in self.boxes) :
                    s += "0"
                elif (i,j) in self.goals :
                    s += "."
                elif (i,j) in self.boxes :
                    s += "O"
                else:
                    s += "_"
            s += "\n"
        s += "> score   : " + str(self.score) + "\n"
        s += "> w, g, b : " + str((self.w_count, self.g_count, self.b_count)) + "\n"
        s += "> terrain : " + str(self.terrain) + "\n"
        s += "> hash    : " + str(self.hash()) + "\n"
        s += "> pushes  : " + str(len(self.move_sequence)) + "\n"
        s += ">\n"
        return s

class PlaceFloor :
    def __init__(self, pos) :
        self.pos = pos
    def update_cursor(self, cursor) :
        cursor.next_actions.discard(self)
        cursor.place_floor(self.pos)
    def __eq__(self, other):
        return isinstance(other, PlaceFloor) and other.pos == self.pos
    def __hash__(self) :
        return hash((0, self.pos));
    def __str__(self) :
        return self.__class__.__name__ + "[" + str(self.pos) + "]";
class PlaceBox :
    def __init__(self, pos) :
        self.pos = pos
    def update_cursor(self, cursor) :
        cursor.next_actions.discard(self)
        cursor.place_box(self.pos)
    def __eq__(self, other):
        return isinstance(other, PlaceBox) and other.pos == self.pos
    def __hash__(self) :
        return hash((1, self.pos));
    def __str__(self) :
        return self.__class__.__name__ + "[" + str(self.pos) + "]";
class PlacePlayer :
    def __init__(self, pos) :
        self.pos = pos
    def update_cursor(self, cursor) :
        cursor.place_player(self.pos)
    def __eq__(self, other):
        return isinstance(other, PlacePlayer) and other.pos == self.pos
    def __hash__(self) :
        return hash((2, self.pos));
    def __str__(self) :
        return self.__class__.__name__ + "[" + str(self.pos) + "]";
class MoveBox :
    def __init__(self, index, direction) :
        self.index = index
        self.direction = direction
    def update_cursor(self, cursor) :
        cursor.move_box (self.index, self.direction)
    def __eq__(self, other):
        return isinstance(other, MoveBox) and other.index == self.index and other.direction == self.direction
    def __hash__(self) :
        return hash((3, self.index, self.direction));
    def __str__(self) :
        return "MoveBox[" + str(self.index) + ", towards " + str(self.direction) + "]"
class Evaluate :
    def __init__(self) :
        pass
    def update_cursor(self, cursor) :
        cursor.evaluate()
    def __eq__(self, other):
        return isinstance(other, Evaluate)
    def __hash__(self) :
        return hash(4);
    def __str__(self) :
        return "Evaluate";

class Node :
    def __init__(self, parent, last_action, cursor) :
        self.parent = parent
        self.children = []
        self.last_action = last_action
        self.visited_count = 1
        self.score = 0.0
        self.average_score = 0.0
        self.cached_cursor = cursor.clone()

    def select(self) :
        pass#print_debug(">> select()")
        node = self
        while len(node.children) > 0 :
            max_ucb = 0.0
            max_node = node.children[0]
            for c in node.children :
                c_ucb = c.ucb()
                if c_ucb > max_ucb :
                    max_ucb = c_ucb
                    max_node = c
            node = max_node
            pass#print_debug("   ... select : " + str(node.last_action))
        return node

    # Assumes that self has not yet been expanded, i.e. that self.children is empty
    def expand(self, visited_hashes) :
        for action in self.cached_cursor.next_actions :
            cursor_clone = self.cached_cursor.clone()
            action.update_cursor(cursor_clone)
            cc_hash = cursor_clone.hash()
            if not cc_hash in visited_hashes :
                child_node = Node(self, action, cursor_clone)
                self.children.append(child_node)
                visited_hashes.add(cc_hash)
            else:
                pass#print_debug("cursor already visited for action " + str(action))
                pass
        pass#print_debug(">> expand() : " + str(len(self.children)) + " new children")

    def random_child(self) :
        if len(self.children) > 0 :
            return self.children[random.randint(0, len(self.children)-1)]
        else :
            return None

    def remove_child(self, child) :
        self.children.remove(child) # NOTE dangerous. can throw if child not in children
        pass#print_debug("remove_child")

    def remove_from_parent(self) :
        if self.parent != None :
            self.parent.remove_child(self)

    def ucb(self, verbose = False) :
        parent = self.parent
        if parent != None :
            explore = 1 * math.sqrt((2.0 + math.log(parent.visited_count)) / self.visited_count)
            if (verbose) :
                print("ucb - exploration : " + str(explore) + ", exploitation : " + str(self.average_score))
            return (self.average_score + explore)
        else:
            return self.average_score

    def backpropagate(self, from_cursor) :
        pass#print_debug(">> backpropagate")
        node = self
        src_score = from_cursor.score
        while node != None :
            node.visited_count += 1
            node.score += src_score
            node.average_score = node.score / node.visited_count
            parent = node.parent
            node = parent

    def __str__(self) :
        s = "Node\n"
        s += "children.count : " + str(len(self.children)) + "\n"
        s += "last_action    : " + str(self.last_action) + "\n"
        s += "score          : " + str(self.score) + "\n"
        s += "visited_count  : " + str(self.visited_count) + "\n"
        s += "average_score  : " + str(self.average_score) + "\n"
        s += "ucb            : " + str(self.ucb) + "\n"
        s += "Cached Cursor :\n" + str(self.cached_cursor)
        return s


def mcts() :
    seed = millitime()
    random.seed(seed)

    visited_hashes = set()

    width, height = 6,6
    cursor = Cursor(width, height)
    root = Node(None, None, cursor)

    best_cursor = cursor
    best_score = -1.0

    #selected = root.select()
    #print(root)
    #print("\nSelected :\n" + str(selected))
    #selected.expand(visited_hashes)
    #print("\nSelected after expansion :\n" + str(selected))
    #child = selected.random_child()
    #print("\nRandom child from selected :\n" + str(child))
    #print("\nSimulating...\n")
    #child_cursor = child.cached_cursor.clone()
    #child_cursor.simulate()
    #print("\nSimulated cursor :\n" + str(child_cursor))

    start_time = millitime()
    iter_count = 0
    now = datetime.datetime.now()
    with open("levels/levels_" + str(width) + "_" + str(height) + "_" + str(now.year) + str(now.month) + str(now.day) + "_" + str(now.hour) + str(now.minute) + str(now.second) + "_" + str(now.microsecond) + ".soko", 'a') as f :
        f.write("> Width : " + str(width) + "\n")
        f.write("> Height : " + str(height) + "\n")
        f.write("> Seed : " + str(seed) + "\n")
        f.write(">\n>\n")
        while (millitime() - start_time < 1000 * 60 * 30) :
            selected = root.select()
            selected.expand(visited_hashes)
            child = selected.random_child()
            if child == None :
                simulated = selected.cached_cursor
                simulated.refresh_score()
                selected.backpropagate(simulated)
                selected.remove_from_parent()
            else:
                simulated = child.cached_cursor.clone()
                simulated.simulate()
                simulated.refresh_score()
                child.backpropagate(simulated)

            if simulated.score > best_score :
                best_score = simulated.score
                best_cursor = simulated
                print("Visited puzzles : " + str(len(visited_hashes)))
                print("Best Cursor yet with score " + str(best_score) + " :\n" + str(best_cursor))
                f.write(best_cursor.string_rep())
                f.write("> Iteration " + str(iter_count) + "\n")
                f.write("\n***")

            if (iter_count % 200 == 0) :
                sys.stdout.write("\riteration " + str(iter_count) + " (" + str(int((millitime() - start_time) / 1000)) + "s)")
                #if (iter_count % 5000 == 0):
                    #input()

            iter_count += 1


mcts()

cursor = Cursor(5,5)
c1 = cursor.clone()
PlaceFloor((2,2)).update_cursor(c1)
PlaceFloor((2,3)).update_cursor(c1)
c2 = cursor.clone()
PlaceFloor((2,3)).update_cursor(c2)
PlaceFloor((2,2)).update_cursor(c2)
print(c1 == c2)
