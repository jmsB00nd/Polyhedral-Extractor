import islpy as isl
from pycparser import c_parser, c_ast

def contains_for(node):
    class ForFinder(c_ast.NodeVisitor):
        def __init__(self):
            self.found = False
        def visit_For(self, n):
            self.found = True
    finder = ForFinder()
    finder.visit(node.stmt)
    return finder.found

class PolyExtract(c_ast.NodeVisitor):
    def __init__(self):
        self.loops = []

    def visit_For(self, node):
        # handling the init part of for loop
        if(isinstance(node.init, c_ast.DeclList)):
            decls = node.init.decls[0]
            loop_var = decls.name
            lb = decls.init.value
        elif(isinstance(node.init, c_ast.Assignment)):
            loop_var = node.init.lvalue.name
            lb = node.init.rvalue.value
        else:
            raise NotImplementedError(f"Unkown init type {type(node.init)}")
            
        # handling the condition part of for loop
        cond = node.cond
        if (isinstance(cond.right, c_ast.BinaryOp)):
            left = cond.right.left.name if isinstance(cond.right.left, c_ast.ID) else cond.right.left.value
            right = cond.right.right.value
            up = f"( {left} {cond.op} {right} )"
        elif (isinstance(cond.right, c_ast.ID)):
            up = cond.right.name
        elif (isinstance(cond.right, c_ast.Constant)):
            up = cond.right.value
        else:
            up = "Uknown"
        
        # handling the step part of for loop 
        if (isinstance(node.next, c_ast.Assignment)):
            step = node.next.rvalue.value
        elif (isinstance(node.next, c_ast.UnaryOp)):
            step = "1"
        else:
            step = "1"
        
        #handling the array refrences within loop body
        arr_refs = []
        
        class ArrayRefCollector(c_ast.NodeVisitor):
            def visit_ArrayRef(self, node):

                def extract_name(node):
                    if (isinstance(node, c_ast.ID)):
                        return node.name
                    elif (isinstance(node, c_ast.ArrayRef)):
                        return extract_name(node.name)
                    else:
                        raise NotImplementedError(f"Uknown node type {type(node)}")
                
                def extract_indices(node):
                    if isinstance(node.name, c_ast.ArrayRef):
                        indices = extract_indices(node.name)
                    else:
                        indices = []
                    idx = node.subscript
                    if isinstance(idx, c_ast.BinaryOp):
                        offset = int(idx.right.value)
                        var = idx.left.name
                        if idx.op == '-':
                            offset = -offset
                        indices.append((var, offset))
                    elif isinstance(idx, c_ast.ID):
                        indices.append((idx.name, 0))
                    elif isinstance(node, c_ast.Constant):
                        indices.append((idx.value, 0))
                    else:
                        raise NotImplementedError(f"unknown index type {type(idx)}")
                    
                    return indices
                    
                    
                name = extract_name(node)
                indices = extract_indices(node)
                arr_refs.append((name, tuple(indices)))
        
        if not contains_for(node):
            arc = ArrayRefCollector()
            arc.visit(node.stmt)

        self.loops.append({
            "var" : loop_var,
            "lb" : lb,
            "ub" : up,
            "step" : step,
            "arr_refs" : arr_refs
        })

        self.generic_visit(node)
        
        
        

            
