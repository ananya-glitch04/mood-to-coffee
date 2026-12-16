"""
Binary Decision Tree — DSA Backbone for Mood-to-Chai Recommender

Each node has:
  - question: str       → the quiz question
  - left: Node          → "Yes" branch
  - right: Node         → "No" branch
  - food: str (optional) → leaf node: the recommended combo

This is a custom-built binary tree — no libraries, pure DSA.
"""


class TreeNode:
    """A node in the binary decision tree."""

    def __init__(self, question: str = "", food: str = ""):
        self.question = question   # Question asked at this node
        self.food = food           # Food combo (only set at leaf nodes)
        self.left = None           # "Yes" branch
        self.right = None          # "No" branch

    def is_leaf(self) -> bool:
        """A leaf node has no children — it holds the food recommendation."""
        return self.left is None and self.right is None

    def add_left(self, node: "TreeNode"):
        """Attach a left (Yes) child."""
        self.left = node

    def add_right(self, node: "TreeNode"):
        """Attach a right (No) child."""
        self.right = node


class DecisionTree:
    """
    The decision tree that navigates user answers to a food recommendation.
    
    Build pattern:
        root
       /    \\
    Q1       Q1
    / \\      / \\
  Q2  Q2   Q2  Q2
 / \\ / \\  / \\ / \\
F1 F2 F3 F4 F1 F2 F3 F4
    
    Each path from root → leaf is a unique quiz journey.
    """

    def __init__(self, root: TreeNode = None):
        self.root = root

    def recommend(self, answers: list) -> str:
        """
        Navigate the tree given a list of 'yes'/'no' answers.
        
        Args:
            answers: List of strings, either "yes" or "no"
        
        Returns:
            The food combo string from the reached leaf node.
        """
        if not self.root:
            return "Chai + Bhaji (the classic fallback)"

        current = self.root
        for answer in answers:
            if current.is_leaf():
                break  # Reached a recommendation early

            if answer.lower() in ("yes", "y", "1"):
                current = current.left
            else:
                current = current.right

            if current is None:
                # Branch doesn't exist — go right as default
                current = current.right if current else current
                if current is None:
                    break

        return current.food if current else "Chai + Bhaji (the classic fallback)"

    def get_all_combos(self) -> list:
        """
        Use DFS to collect all possible food recommendations
        (i.e., all leaf node food values).
        
        Time: O(n) where n = number of nodes
        Space: O(h) where h = tree height (recursion stack)
        """
        results = []
        self._dfs_collect(self.root, results)
        return results

    def _dfs_collect(self, node: TreeNode, results: list):
        """Helper: depth-first traversal to find all leaf foods."""
        if node is None:
            return
        if node.is_leaf():
            results.append(node.food)
            return
        self._dfs_collect(node.left, results)
        self._dfs_collect(node.right, results)

    def tree_height(self) -> int:
        """Calculate tree height — useful for analyzing tree balance."""
        return self._height(self.root)

    def _height(self, node: TreeNode) -> int:
        """Recursive height calculation."""
        if node is None:
            return 0
        return 1 + max(self._height(node.left), self._height(node.right))

    def __str__(self):
        """String representation of the tree (pre-order traversal)."""
        lines = []
        self._print_tree(self.root, lines, prefix="", is_left=True)
        return "\n".join(lines)

    def _print_tree(self, node, lines, prefix, is_left):
        """Pretty-print the tree structure."""
        if node is None:
            return
        if node.is_leaf():
            lines.append(f"{prefix}{'└── ' if is_left else '┌── '}🍽️ {node.food}")
        else:
            lines.append(f"{prefix}{'│   ' if is_left else '    '}{prefix[:-4] if not is_left else ''}❓ {node.question}")
            if node.left or node.right:
                extension = "├── " if node.right else "└── "
                self._print_tree(node.left, lines, prefix + ("    " if is_left else "│   "), True)
                self._print_tree(node.right, lines, prefix + ("    " if is_left else "│   "), False)