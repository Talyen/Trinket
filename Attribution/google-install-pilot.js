function main() {
  const a = AdsApp.currentAccount();
  if (!/Trinket/i.test(a.getName()) || a.getCurrencyCode() !== 'USD' || a.getTimeZone() !== 'America/Los_Angeles') throw Error('Account mismatch');
  if (Utilities.formatDate(new Date(), a.getTimeZone(), 'yyyy-MM-dd') !== '2026-12-24') throw Error('Expired');
  const name = 'Trinket G8 | US iOS installs | Dec 24-25';
  if (AdsApp.search("SELECT campaign.id FROM campaign WHERE campaign.name LIKE 'Trinket G8%' LIMIT 1").hasNext()) throw Error('G8 exists');
  const root = 'customers/' + a.getCustomerId().replace(/-/g, '') + '/';
  const budget = root + 'campaignBudgets/-1';
  const campaign = root + 'campaigns/-2';
  const group = root + 'adGroups/-3';
  const ops = [
    {campaignBudgetOperation: {create: {resourceName: budget, name: name, amountMicros: '5000000', explicitlyShared: false, deliveryMethod: 'STANDARD'}}},
    {campaignOperation: {create: {
      resourceName: campaign, name: name, status: 'PAUSED', campaignBudget: budget,
      startDateTime: '2026-12-24 00:00:00', endDateTime: '2026-12-25 23:59:59',
      advertisingChannelType: 'MULTI_CHANNEL', advertisingChannelSubType: 'APP_CAMPAIGN',
      containsEuPoliticalAdvertising: 'DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING',
      appCampaignSetting: {appId: '6811284921', appStore: 'APPLE_APP_STORE', biddingStrategyGoalType: 'OPTIMIZE_INSTALLS_WITHOUT_TARGET_INSTALL_COST'},
      maximizeConversions: {}
    }}},
    {adGroupOperation: {create: {campaign: campaign, resourceName: group, name: 'G8 | Strategy RPG', status: 'ENABLED'}}},
    {adGroupAdOperation: {create: {adGroup: group, status: 'ENABLED', ad: {appAd: {
      headlines: [{text: 'Turn-Based Fantasy RPG'}, {text: 'Pick a Companion'}, {text: 'Play Three Chapters Free'}],
      descriptions: [{text: 'Choose a hero and a companion. Plan each turn in an offline fantasy RPG.'}, {text: 'Play the first three chapters free. Unlock the rest for $4.99 with one purchase.'}]
    }}}}}
  ];
  console.log('App ad only');
  const results = AdsApp.mutateAll(ops, {partialFailure: false});
  if (results.length !== ops.length) throw Error('Incomplete response');
  for (const r of results) if (!r.isSuccessful()) throw Error(r.getErrorMessages().join(' '));
  console.log(AdsApp.getExecutionInfo().isPreview() ? 'G8 preview accepted' : 'G8 created paused');
}
