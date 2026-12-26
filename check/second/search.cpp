// Two searches over subsets of at most 64 points. Sets are bit masks, written in hexadecimal.
//   search polygons k   reads n and the turns of all triples i < j < k as + or -,
//                       writes all sets of k points in convex position
//   search heaviest     reads n, n weights, and sets that are not allowed,
//                       writes the largest weight of a set that contains none of them
//   search list w       the same input, writes all such sets of weight at least w
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
typedef uint64_t set;
int n, size;
set left[64][64];                       // left[p][q]: the points to the left of the line from p to q

// A point is a corner of the convex hull if from it one can walk to another point such that
// all the others lie on the left. A set is in convex position if all its points are corners.
bool convex(set s) {
    for (set a = s; a; a &= a - 1) {
        int p = __builtin_ctzll(a);
        bool corner = false;
        for (set b = s ^ (1ull << p); b && !corner; b &= b - 1) {
            int q = __builtin_ctzll(b);
            corner = !(s & ~(1ull << p | 1ull << q | left[p][q]));
        }
        if (!corner) return false;
    }
    return true;
}
void polygons(int next, set s, int count) {
    if (count == size) { printf("%llx\n", (unsigned long long)s); return; }
    for (int p = next; p < n; p++)      // subsets of a set in convex position are in convex position
        if (count < 3 || convex(s | 1ull << p)) polygons(p + 1, s | 1ull << p, count + 1);
}

long long weight[64], rest[65], best, least;
bool listing;
std::vector<set> forbidden[64];         // by the last point, which is left out
void choose(int p, set s, long long sum) {
    if (listing) {
        if (sum + rest[p] < least) return;
        if (p == n) { printf("%llx\n", (unsigned long long)s); return; }
    } else {
        if (sum > best) best = sum;
        if (p == n || sum + rest[p] <= best) return;
    }
    bool allowed = true;
    const std::vector<set> &f = forbidden[p];
    for (size_t i = 0; i < f.size() && allowed; i += 32) {      // blocks are faster than single sets
        size_t end = i + 32 < f.size() ? i + 32 : f.size();
        int bad = 0;
        for (size_t j = i; j < end; j++) bad |= !(f[j] & ~s);
        allowed = !bad;
    }
    if (allowed) choose(p + 1, s | 1ull << p, sum + weight[p]);
    choose(p + 1, s, sum);
}

int main(int, char **argument) {
    if (scanf("%d", &n) != 1) return 1;
    if (!strcmp(argument[1], "polygons")) {
        size = atoi(argument[2]);
        for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) for (int k = j + 1; k < n; k++) {
            char c;
            if (scanf(" %c", &c) != 1) return 1;
            int a = i, b = c == '+' ? j : k, d = c == '+' ? k : j;      // a, b, d turn left
            left[a][b] |= 1ull << d; left[b][d] |= 1ull << a; left[d][a] |= 1ull << b;
        }
        polygons(0, 0, 0);
        return 0;
    }
    for (int i = 0; i < n; i++) if (scanf("%lld", weight + i) != 1) return 1;
    for (unsigned long long f; scanf("%llx", &f) == 1;) {
        int last = 63 - __builtin_clzll(f);
        forbidden[last].push_back(f ^ 1ull << last);
    }
    // rest[p] is the answer for the points p, ..., n-1 alone. It bounds what can still be added.
    for (int p = n - 1; p >= 0; p--) {
        best = rest[p + 1];
        choose(p + 1, 1ull << p, weight[p]);
        rest[p] = best;
    }
    if (strcmp(argument[1], "list")) { printf("%lld\n", rest[0]); return 0; }
    listing = true;
    least = atoll(argument[2]);
    choose(0, 0, 0);
}
