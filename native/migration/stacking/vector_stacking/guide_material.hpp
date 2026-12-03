#pragma once
namespace af_stack_vector {
struct PatchPoint { Vec cover,under; };
struct PatchSpan { int cover,under;size_t start,end; };
struct PatchContact { std::vector<PatchSpan> spans;std::vector<PatchPoint> points; };
static FixedPolygon clipped_bary(FixedPolygon poly,const Mask& mask) {
    double sign=0;for(size_t j=0;j<mask.barycentrics.size();++j){auto a=mask.barycentrics[j],b=mask.barycentrics[(j+1)%mask.barycentrics.size()];sign+=a.y*b.z-a.z*b.y;}
    for(size_t j=0;j<mask.barycentrics.size();++j){auto a=mask.barycentrics[j],b=mask.barycentrics[(j+1)%mask.barycentrics.size()];
        poly=fixed_clip(poly,[&](Vec p){return (sign<0?-1:1)*((b.y-a.y)*(p.z-a.z)-(b.z-a.z)*(p.y-a.y));},1e-12);}return poly;
}

static void projected(const Side& side,int f,Vec origin,const LyFrame& plane,Vec* out) {
    for(int j=0;j<3;++j)out[j]=ly_project(sub(side.base[side.faces[3*f+j]],origin),plane);
}
static void matched_polygon(PatchContact& result,const Mask& mask,int under,const Vec* cover,const Vec* donor) {
    const double den=ly_cross(sub(cover[1],cover[0]),sub(cover[2],cover[0]));
    const double donor_den=ly_cross(sub(donor[1],donor[0]),sub(donor[2],donor[0]));
    if(den==0.||donor_den==0.)return;
    FixedPolygon bary;
    for(int j=0;j<3;++j)bary.push_back(cached_bary(donor[j],cover,den));
    for(int j=0;j<3;++j)bary=fixed_clip(bary,[j](Vec p){return (&p.x)[j];});
    bary=clipped_bary(bary,mask);
    if(bary.size()<3||fixed_area(bary)*std::abs(den)<1e-14)return;
    const size_t first=result.points.size();
    for(Vec c:bary)result.points.push_back({c,cached_bary(weighted(cover,c),donor,donor_den)});
    result.spans.push_back({mask.face,under,first,result.points.size()});
}
static void match_face(PatchContact& result,const Side& cover,const Side& source,const Mask& mask,const std::vector<int>& candidates) {
    Vec triangle[3];face(cover,mask.face,triangle);
    const Vec n=cross(sub(triangle[1],triangle[0]),sub(triangle[2],triangle[0]));
    if(norm(n)==0.)return;
    const auto plane=ly_frame(mul(n,1./norm(n)));
    Vec c[3];projected(cover,mask.face,triangle[0],plane,c);
    for(int f:candidates) {
        Vec d[3];projected(source,f,triangle[0],plane,d);
        if(std::max({std::abs(d[0].z),std::abs(d[1].z),std::abs(d[2].z)})>1e-8)continue;
        matched_polygon(result,mask,f,c,d);
    }
}
static PatchContact patch_contact(const Side& cover,const Side& under,const std::vector<Mask>& masks,const State& state,std::atomic<bool>& cancel) {
    const auto& receiver=state.materials.at(cover.id).guide_faces;
    const auto& donor=state.materials.at(under.id).guide_faces;
    std::map<int64_t,std::vector<int>> face_index;
    for(int i=0;i<int(donor.size());++i)face_index[donor[i]].push_back(i);
    PatchContact result;
    for(const auto& mask:masks) {
        require(!cancel,"PAIR_CANCELLED");
        auto found=face_index.find(receiver.at(mask.face));
        if(found!=face_index.end())match_face(result,cover,under,mask,found->second);
        auto bytes=result.points.capacity()*sizeof(PatchPoint)+result.spans.capacity()*sizeof(PatchSpan);
        require(bytes<=state.bases.settings.result_bytes,"STACK_GUIDE_CONTACT_BUDGET");
    }
    return result;
}
static Vec sampled(const Side& s,const std::vector<Vec>& field,int f,Vec weights) {
    Vec t[3];for(int j=0;j<3;++j)t[j]=field[s.faces[3*f+j]];
    return weighted(t,weights);
}
static std::vector<Match> material_matches(const Side& cover,const Side& under,const PatchContact& patch) {
    std::vector<Match> result(cover.base.size());
    for(auto span:patch.spans)for(size_t p=span.start;p<span.end;++p) {
        const auto& hit=patch.points[p];
        for(int j=0;j<3;++j)if((&hit.cover.x)[j]>=1.-1e-9) {
            auto& match=result[cover.faces[3*span.cover+j]];
            match.face=span.under;
            auto own=sampled(under,under.own,span.under,hit.under);
            auto base=sampled(under,under.base,span.under,hit.under);
            match.bonus=eigen(sub(own,base));
        }
    }
    return result;
}
}
namespace af_layer {
static void validate_material_order(const Side& outer,const Side& inner,const State& s,std::atomic<bool>& cancel) {
    using namespace af_stack_vector;
    const auto& cover=s.bases.sides[s.bases.indices.at(outer.id)];
    const auto& under=s.bases.sides[s.bases.indices.at(inner.id)];
    std::vector<Mask> masks;explicit_masks(masks,s,outer.id,inner.id);
    const auto patch=patch_contact(cover,under,masks,s,cancel);
    for(const auto& span:patch.spans)for(size_t i=span.start;i<span.end;++i) {
        const auto& hit=patch.points[i];
        Vec a=sampled(cover,outer.own,span.cover,hit.cover),b=sampled(under,inner.own,span.under,hit.under);
        const double gap=dot(mean_direction(under,span.under),sub(a,b));
        require(gap+2e-7>=s.settings.clearance,"EXPLICIT_GUIDE_MATERIAL_PENETRATION");
    }
}
}
