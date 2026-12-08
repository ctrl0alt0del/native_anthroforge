#pragma once
// Small insertion-ordered set of indices with ECMAScript Set semantics: adding an existing
// member keeps its position; erasing and re-adding moves it to the end. Linear lookups suit
// the small neighbourhoods (mesh one-rings, graph adjacency) it holds.
#include <algorithm>
#include <vector>

namespace af {
class OrderedSet {
public:
    void add(int value) { if(!has(value)) items.push_back(value); }
    void erase(int value) {
        const auto found=std::find(items.begin(),items.end(),value);
        if(found!=items.end()) items.erase(found);
    }
    bool has(int value) const { return std::find(items.begin(),items.end(),value)!=items.end(); }
    size_t size() const { return items.size(); }
    void clear() { items.clear(); }
    int front() const { return items.front(); }
    std::vector<int>::const_iterator begin() const { return items.begin(); }
    std::vector<int>::const_iterator end() const { return items.end(); }
private:
    std::vector<int> items;
};
}
