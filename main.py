import islpy as isl
from pycparser import c_parser, c_ast
from PolyExtract import PolyExtract

# the c code we want to parse
code = r"""
void kernel(double A[N][M], double B[N][M]) {
  for (int i = 1; i < N-1; i += 1) {
    for (int j = 1; j < M-1; j += 1) {
      B[i][j] = A[i-1][j] + A[i][j] + A[i+1][j];
    }
  }
}
"""

parser = c_parser.CParser()
ast = parser.parse(code)
extractor = PolyExtract()
extractor.visit(ast)

print(extractor.loops)


# -------------------------------
# ISL: Build Domain + Access Relations
# -------------------------------
ctx = isl.Context()
params = ["N", "M"]

# --- Build full domain
domain_constraints = []
loop_vars = []

for loop in extractor.loops:
    var = loop["var"]
    lb = loop["lb"]
    ub = loop["ub"]
    loop_vars.append(var)
    domain_constraints.append(f"{lb} <= {var} and {var} < {ub}")

domain_str = f"{{ [{', '.join(loop_vars)}] : {' and '.join(domain_constraints)} }}"
domain = isl.Set.read_from_str(ctx, f"[{', '.join(params)}] -> {domain_str}")
print("Domain:\n", domain)

# --- Access relations from the innermost loop
access_maps = []

# Only use accesses from the innermost loop
last_loop = extractor.loops[-1]
loop_vars = [l["var"] for l in extractor.loops]

for arr_name, idxs in last_loop["refs"]:
    idx_exprs = []
    for var, offset in idxs:
        if offset == 0:
            idx_exprs.append(var)
        elif offset > 0:
            idx_exprs.append(f"{var}+{offset}")
        else:
            idx_exprs.append(f"{var}{offset}")
    map_str = f"{{ [{', '.join(loop_vars)}] -> {arr_name}[{', '.join(idx_exprs)}] }}"
    access_map = isl.Map.read_from_str(ctx, f"[{', '.join(params)}] -> {map_str}")
    access_maps.append(access_map)

print("\nAccess relations:")
for amap in access_maps:
    print(amap)
