
class TreeNode:
    def __init__(self, name, path, is_file=False):
        self.name = name
        self.path = path
        self.is_file = is_file
        self.children = []

    def add_child(self, child):
        self.children.append(child)


class NaryTree:
    def __init__(self, root_name, root_path):
        self.root = TreeNode(root_name, root_path)

    def add_node(self, parent_path, name, path, is_file=False):
        parent = self.find_node(parent_path)

        if parent is None:
            return False

        new_node = TreeNode(name, path, is_file)
        parent.add_child(new_node)
        return True

    def find_node(self, path):
        return self._find_node(self.root, path)

    def _find_node(self, current, path):
        if current.path == path:
            return current

        for child in current.children:
            result = self._find_node(child, path)

            if result is not None:
                return result

        return None

    def display_tree(self, node=None, level=0):
        if node is None:
            node = self.root

        prefix = "    " * level
        label = "FILE" if node.is_file else "FOLDER"

        print(f"{prefix}[{label}] {node.name}")

        for child in node.children:
            self.display_tree(child, level + 1)

    def count_nodes(self):
        return self._count_nodes(self.root)

    def _count_nodes(self, node):
        total = 1

        for child in node.children:
            total += self._count_nodes(child)

        return total
