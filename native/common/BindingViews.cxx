#include "BindingOwners.hxx"
#include "BindingViews.hxx"
#include <algorithm>
#include <atomic>
#include <mutex>
#include <unordered_map>

namespace
{
std::atomic<std::size_t> liveStates{0};
}
class OCCTBinding::ViewOwnerState
{
public:
  ViewOwnerState(const void* value,std::vector<const void*> pointers)
    :root(value),aliases(std::move(pointers)) { ++liveStates; }
  ~ViewOwnerState() { --liveStates; }
  const void* root;
  std::vector<const void*> aliases;
  bool alive=true;
};
namespace
{
struct Registry
{
  std::mutex gate;
  std::unordered_map<const void*,OCCTBinding::ViewOwnerToken> aliases;
};
Registry& State() { static Registry state;return state; }
}
void OCCTBinding::RegisterViewStorage(const void* root,std::vector<const void*> aliases)
{
  if(!root || aliases.empty())throw std::invalid_argument("Missing native buffer owner identity");
  if(std::find(aliases.begin(),aliases.end(),nullptr)!=aliases.end())throw std::invalid_argument("Null native buffer owner alias");
  aliases.push_back(root);
  std::sort(aliases.begin(),aliases.end(),std::less<const void*>{});
  aliases.erase(std::unique(aliases.begin(),aliases.end()),aliases.end());
  auto fresh=std::make_shared<ViewOwnerState>(root,std::move(aliases));
  auto& state=State();std::lock_guard<std::mutex> guard(state.gate);
  for(const void* alias:fresh->aliases)
    if(state.aliases.count(alias))throw std::logic_error("Native buffer owner alias already registered");
  std::size_t inserted=0;
  try
  {
    for(const void* alias:fresh->aliases) { state.aliases.emplace(alias,fresh);++inserted; }
  }
  catch(...)
  {
    for(std::size_t i=0;i<inserted;++i)state.aliases.erase(fresh->aliases[i]);
    throw;
  }
}
void OCCTBinding::InvalidateViewStorage(const void* alias) noexcept
{
  auto& state=State();std::lock_guard<std::mutex> guard(state.gate);
  auto found=state.aliases.find(alias);
  if(found==state.aliases.end())return;
  auto token=found->second;token->alive=false;
  for(const void* pointer:token->aliases)
  {
    auto item=state.aliases.find(pointer);
    if(item!=state.aliases.end() && item->second==token)state.aliases.erase(item);
  }
}
OCCTBinding::ViewOwnerToken OCCTBinding::AcquireViewOwner(const void* alias)
{
  auto& state=State();std::lock_guard<std::mutex> guard(state.gate);
  auto found=state.aliases.find(alias);
  if(found==state.aliases.end() || !found->second->alive)throw InvalidatedBufferView();
  return found->second;
}
void OCCTBinding::RequireViewOwner(const ViewOwnerToken& token)
{
  auto& state=State();std::lock_guard<std::mutex> guard(state.gate);
  if(!token || !token->alive)throw InvalidatedBufferView();
  // No owner object is read by these registry checks. An owner-refresh
  // failure on any public base alias invalidates the view as well.
  for(const void* alias:token->aliases)RequireValidProxy(alias);
}
OCCTBinding::ViewRegistryStatistics OCCTBinding::GetViewRegistryStatistics()
{
  auto& state=State();std::lock_guard<std::mutex> guard(state.gate);
  std::size_t owners=0;
  for(const auto& item:state.aliases)if(item.first==item.second->root)++owners;
  return {owners,state.aliases.size(),liveStates.load()};
}
